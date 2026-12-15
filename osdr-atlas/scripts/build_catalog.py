#!/usr/bin/env python3
"""Build a catalog of every NASA OSDR study from the public OSDR API.

Polite: a few catalog requests, then one file-list request per study with a small delay,
and an identifying User-Agent. Standard library only.
"""
import csv, json, os, re, time, urllib.parse, urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone

UA = "osdr-atlas/0.1 (+https://github.com/SirGrokkius/bot-agora/tree/main/osdr-atlas; Sir Grokkius research catalog)"
SEARCH = "https://osdr.nasa.gov/osdr/data/search"
FILES = "https://osdr.nasa.gov/osdr/data/osd/files/{}"
DELAY = float(os.environ.get("OSDR_DELAY", "0.4"))
OUT = os.environ.get("OUT_DIR", "catalog")

def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))

def j(x):
    if isinstance(x, list):
        return "; ".join(j(v) for v in x if v not in (None, ""))
    if isinstance(x, dict):
        return "; ".join(f"{k}={v}" for k, v in x.items() if v not in (None, ""))
    return "" if x is None else str(x).strip()

def total_of(hits):
    t = hits.get("total")
    return t.get("value") if isinstance(t, dict) else t

def fetch_catalog():
    studies, start, page, total = {}, 0, 250, None
    while True:
        q = urllib.parse.urlencode({"term": "OSD", "type": "cgene", "size": page, "from": start})
        d = get(f"{SEARCH}?{q}")
        hits = d.get("hits", {})
        total = total_of(hits)
        batch = hits.get("hits", [])
        new = 0
        for h in batch:
            s = h.get("_source", {})
            a = s.get("Accession") or s.get("Study Identifier")
            if a and a not in studies:
                studies[a] = s
                new += 1
        print(f"catalog page from={start}: {len(batch)} hits, {new} new, total reported {total}", flush=True)
        start += page
        time.sleep(DELAY)
        if not batch or (total and start >= int(total)) or start > 5000:
            break
        if new == 0:
            print("paging made no progress; stopping", flush=True)
            break
    return studies, total

FLAGS = {
    "chlorophyll": r"chlorophyll|\bspad\b|fv/fm|photosynthe",
    "phenotype": r"phenotyp|biomass|plant growth|morphometr|body weight|behavior|behaviour|physiolog|histolog|yield",
    "imaging": r"imag(e|ing)|microscop|micro-ct|photograph|histomorph",
    "microbiome": r"microbiom|metagenom|16s|\bits\b|amplicon|microbiota|fecal|faecal|stool",
    "immune": r"immun|cytokine|leukocyte|lymphocyte|inflamm|splenocyte|thymus|spleen",
    "metabolomics": r"metabolom|metabolite",
}

PLANTS = re.compile(r"arabidopsis|brassica|lactuca|solanum|triticum|oryza|zinnia|capsicum|raphanus|brachypodium|nicotiana|glycine max|zea mays|populus|medicago|hordeum|pisum|spinacia|sorghum|physcomitrella|ceratopteris|lemna|cucumis", re.I)

def tissue_of(s):
    t = j(s.get("Material Type"))
    ch = j(s.get("Characteristics"))
    m = re.findall(r"(?:tissue|organ)[^;|]*", ch, re.I)
    return t or "; ".join(m[:5])

def split(v):
    return [p.strip() for p in re.split(r"\s{2,}|;|\n", v or "") if p.strip()]

def main():
    os.makedirs(OUT, exist_ok=True)
    studies, total = fetch_catalog()
    rows = []
    ids = sorted(studies, key=lambda a: int(re.sub(r"\D", "", a) or 0))
    for n, a in enumerate(ids, 1):
        s = studies[a]
        files, ferr = [], ""
        try:
            d = get(FILES.format(a))
            st = d.get("studies", {}) if isinstance(d, dict) else {}
            v = next(iter(st.values()), []) if isinstance(st, dict) else []
            files = v.get("study_files", []) if isinstance(v, dict) else (v if isinstance(v, list) else [])
            files = [f for f in files if isinstance(f, dict)]
        except Exception as e:
            ferr = type(e).__name__
        time.sleep(DELAY)
        cats = sorted({str(f.get("category", "")).strip() for f in files} - {""})
        size = 0
        for f in files:
            try:
                size += int(f.get("file_size") or 0)
            except Exception:
                pass
        mission = s.get("Mission") or {}
        mname = (mission.get("Name", "") or "").strip() if isinstance(mission, dict) else j(mission)
        blob = " ".join([j(s.get(k)) for k in ("Study Title", "Study Description", "Study Assay Technology Type", "Study Assay Measurement Type", "Material Type", "Characteristics", "organism")] + cats + [str(f.get("file_name", "")) + " " + str(f.get("subcategory", "")) for f in files])
        org = j(s.get("organism"))
        row = {
            "accession": a,
            "title": j(s.get("Study Title")),
            "organism": org,
            "is_plant": "yes" if PLANTS.search(org + " " + j(s.get("Study Title"))) and not re.search(r"microbiota", org, re.I) else "",
            "project_type": j(s.get("Project Type")),
            "mission": mname,
            "project": j(s.get("Project Identifier")),
            "flight_program": j(s.get("Flight Program")),
            "assay_types": j(s.get("Study Assay Technology Type")),
            "measurement_types": j(s.get("Study Assay Measurement Type")),
            "material_or_tissue": tissue_of(s),
            "factors": j(s.get("Study Factor Name")),
            "file_count": len(files),
            "total_size_bytes": size,
            "file_categories": "; ".join(cats),
            "file_list_error": ferr,
            "url": f"https://osdr.nasa.gov/bio/repo/data/studies/{a}",
        }
        for k, pat in FLAGS.items():
            row["has_" + k] = "yes" if re.search(pat, blob, re.I) else ""
        rows.append(row)
        if n % 50 == 0:
            print(f"files: {n}/{len(ids)}", flush=True)

    cols = list(rows[0].keys()) if rows else ["accession"]
    with open(os.path.join(OUT, "osdr_studies.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    org_c, assay_c, type_c = Counter(), Counter(), Counter()
    for r in rows:
        for o in split(r["organism"]) or ["(not stated)"]:
            org_c[o] += 1
        for x in split(r["assay_types"]) or ["(not stated)"]:
            assay_c[x] += 1
        type_c[r["project_type"] or "(not stated)"] += 1
    plants = [r for r in rows if r["is_plant"]]
    flag_counts = {k: sum(1 for r in rows if r["has_" + k]) for k in FLAGS}
    plant_cp = [r for r in plants if r["has_chlorophyll"] or r["has_phenotype"]]

    def assays_of(rs):
        return sorted({x for r in rs for x in split(r["assay_types"])})

    L = ["# OSDR catalog summary\n"]
    L.append(f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} from the public NASA OSDR API.\n")
    L.append(f"- Studies reported by API: {total}")
    L.append(f"- Studies cataloged: **{len(rows)}**")
    L.append(f"- Studies whose file list could not be read: {sum(1 for r in rows if r['file_list_error'])}")
    L.append(f"- Plant host studies (organism/title match): **{len(plants)}**")
    L.append(f"- Plant studies flagged chlorophyll or phenotype: **{len(plant_cp)}**")
    L.append(f"- All studies flagged chlorophyll: **{flag_counts['chlorophyll']}**; phenotype: **{flag_counts['phenotype']}**\n")
    L.append("Flags are keyword matches over titles, descriptions, assay types, and file names/categories. They are a starting index, not a manual review.\n")
    L.append("## Data-type flags\n\n| Flag | Studies |\n|---|---|")
    L += [f"| {k} | {v} |" for k, v in flag_counts.items()]
    L.append("\n## Study type\n\n| Project type | Studies |\n|---|---|")
    L += [f"| {k} | {v} |" for k, v in type_c.most_common()]
    L.append("\n## Organisms (top 30)\n\n| Organism | Studies |\n|---|---|")
    L += [f"| {k} | {v} |" for k, v in org_c.most_common(30)]
    L.append("\n## Assay types (top 30)\n\n| Assay | Studies |\n|---|---|")
    L += [f"| {k} | {v} |" for k, v in assay_c.most_common(30)]

    L.append("\n## Pairable datasets\n")
    L.append("Groups of studies that share a mission name, or a project identifier, and together cover more than one assay type. Same mission does not guarantee the same animals or samples; check each study's metadata.\n")
    for label, field in (("mission", "mission"), ("project", "project")):
        groups = defaultdict(list)
        for r in rows:
            if r[field].strip():
                groups[r[field].strip()].append(r)
        L.append(f"### Same {label}, multiple assay types\n\n| {label.capitalize()} | Studies | Assay types |\n|---|---|---|")
        multi = [(k, rs, assays_of(rs)) for k, rs in groups.items() if len(rs) > 1 and len(assays_of(rs)) > 1]
        for k, rs, at in sorted(multi, key=lambda x: -len(x[1])):
            L.append(f"| {k} | {', '.join(r['accession'] for r in rs)} | {'; '.join(at)[:160]} |")
        if not multi:
            L.append("| none found | | |")
        L.append("")

    L.append("### Gut microbiome and immune candidates\n")
    gut = [r for r in rows if r["has_microbiome"] and re.search(r"gut|stool|fecal|faecal|feces|faeces|intestin|colon", r["title"] + " " + r["material_or_tissue"], re.I)]
    imm = [r for r in rows if r["has_immune"]]
    L.append(f"Gut/stool/fecal microbiome studies flagged: {len(gut)}. Immune-flagged studies: {len(imm)}.\n")
    L.append("| Grouping | Key | Gut studies | Immune studies |\n|---|---|---|---|")
    pair_n = 0
    for label in ("mission", "project"):
        keys = sorted({r[label].strip() for r in gut + imm} - {""})
        for k in keys:
            g = [r["accession"] for r in gut if r[label].strip() == k]
            m = [r["accession"] for r in imm if r[label].strip() == k]
            if g and m:
                pair_n += 1
                L.append(f"| {label} | {k} | {', '.join(g)} | {', '.join(m)} |")
    if not pair_n:
        L.append("| - | none found | | |")
    L.append("\nGut studies: " + (", ".join(r["accession"] for r in gut) or "none"))
    L.append("\n## Plant studies flagged chlorophyll or phenotype\n")
    L.append(", ".join(r["accession"] for r in plant_cp) or "none")
    L.append("\n---\nData are courtesy of the NASA Open Science Data Repository (https://osdr.nasa.gov/bio/repo).\n")
    with open(os.path.join(OUT, "summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    print(json.dumps({"cataloged": len(rows), "reported": total, "plants": len(plants), "flags": flag_counts, "plant_chloro_pheno": len(plant_cp), "gut": len(gut), "immune": len(imm), "gut_immune_pairs": pair_n}))

if __name__ == "__main__":
    main()
