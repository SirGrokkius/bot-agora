#!/usr/bin/env python3
"""OSD-750 Experiment 1: compost effect on potato harvest biomass.

Reads the tidy extract explorer/data/osd750_plant_growth.csv (from OSDR
LSDS-165_PlantGrowth_Goyer2026_Data2_TRANSFORMED.csv) and writes
findings/osd750_compost_stats.json plus a CSV of group summaries.

Groups (decoded from the OSD-750 ISA metadata):
  ADK = Adkins-series sandy soil (Oregon), terrestrial reference
  LMS = Lunar Mare Simulant LMS-1E (Exolith Labs)
  00/15/30 = vermicompost (worm castings) % v/v
"""
import json, itertools, math, sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.stats.multicomp import pairwise_tukeyhsd
from statsmodels.stats.multitest import multipletests

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "explorer/data/osd750_plant_growth.csv"
OUT = ROOT / "findings"
OUT.mkdir(exist_ok=True)

df = pd.read_csv(SRC)
df["group"] = df["soil"] + "_" + df["compost_percent"].astype(str).str.zfill(2)
df["compost"] = df["compost_percent"].astype(int)
ORDER = ["ADK_00", "ADK_15", "ADK_30", "LMS_00", "LMS_15", "LMS_30"]
METRICS = ["total_wet_biomass_g", "aboveground_wet_biomass_g", "total_tuber_wet_biomass_g", "harvest_index_pct"]

def hedges_g(a, b):
    na, nb = len(a), len(b)
    sp = math.sqrt(((na - 1) * np.var(a, ddof=1) + (nb - 1) * np.var(b, ddof=1)) / (na + nb - 2))
    d = (np.mean(a) - np.mean(b)) / sp if sp > 0 else float("nan")
    J = 1 - 3 / (4 * (na + nb) - 9)
    return d * J

def welch_ci(a, b, alpha=0.05):
    diff = np.mean(a) - np.mean(b)
    va, vb = np.var(a, ddof=1) / len(a), np.var(b, ddof=1) / len(b)
    se = math.sqrt(va + vb)
    dfree = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
    t = stats.t.ppf(1 - alpha / 2, dfree)
    return diff, diff - t * se, diff + t * se

res = {"source": str(SRC.relative_to(ROOT)), "n_total": int(len(df)), "metrics": {}}
summary_rows = []

for m in METRICS:
    groups = {g: df.loc[df.group == g, m].astype(float).values for g in ORDER}
    desc = {}
    for g in ORDER:
        v = groups[g]
        se = v.std(ddof=1) / math.sqrt(len(v))
        tcrit = stats.t.ppf(0.975, len(v) - 1)
        desc[g] = dict(n=int(len(v)), mean=float(v.mean()), sd=float(v.std(ddof=1)),
                       se=float(se), ci95_low=float(v.mean() - tcrit * se), ci95_high=float(v.mean() + tcrit * se),
                       median=float(np.median(v)), min=float(v.min()), max=float(v.max()))
        summary_rows.append(dict(metric=m, group=g, **{k: round(x, 4) for k, x in desc[g].items()}))

    # One-way across the 6 groups
    F, p_anova = stats.f_oneway(*[groups[g] for g in ORDER])
    H, p_kw = stats.kruskal(*[groups[g] for g in ORDER])
    N, k = len(df), len(ORDER)
    grand = df[m].mean()
    ss_b = sum(len(groups[g]) * (groups[g].mean() - grand) ** 2 for g in ORDER)
    ss_t = ((df[m] - grand) ** 2).sum()
    eta2 = ss_b / ss_t
    omega2 = (ss_b - (k - 1) * (ss_t - ss_b) / (N - k)) / (ss_t + (ss_t - ss_b) / (N - k))
    eps2_kw = (H - k + 1) / (N - k)
    # Levene / Shapiro for assumptions
    lev_W, lev_p = stats.levene(*[groups[g] for g in ORDER], center="median")
    shap = {g: float(stats.shapiro(groups[g]).pvalue) for g in ORDER}

    # Two-way ANOVA (Type II, unbalanced)
    d2 = df[["soil", "compost", m]].rename(columns={m: "y"})
    d2["compost"] = d2["compost"].astype("category")
    model = smf.ols("y ~ C(soil) * C(compost)", data=d2).fit()
    aov = sm.stats.anova_lm(model, typ=2)
    ss_err = aov.loc["Residual", "sum_sq"]
    two_way = {}
    for term in ["C(soil)", "C(compost)", "C(soil):C(compost)"]:
        ss = aov.loc[term, "sum_sq"]
        two_way[term] = dict(df=int(aov.loc[term, "df"]), F=float(aov.loc[term, "F"]),
                             p=float(aov.loc[term, "PR(>F)"]),
                             partial_eta2=float(ss / (ss + ss_err)))

    # Linear dose response of compost within each soil (OLS slope per +15% step and per +1%)
    slopes = {}
    for s in ["ADK", "LMS"]:
        sub = df[df.soil == s]
        lr = stats.linregress(sub["compost"].astype(float), sub[m].astype(float))
        tcrit = stats.t.ppf(0.975, len(sub) - 2)
        slopes[s] = dict(n=int(len(sub)), slope_per_pct=float(lr.slope), ci95=[float(lr.slope - tcrit * lr.stderr), float(lr.slope + tcrit * lr.stderr)],
                         p=float(lr.pvalue), r2=float(lr.rvalue ** 2))

    # Post hoc: Tukey HSD across 6 groups, Welch t with Holm, Mann-Whitney with Holm
    tk = pairwise_tukeyhsd(df[m].astype(float), df["group"], alpha=0.05)
    tdf = pd.DataFrame(tk.summary().data[1:], columns=tk.summary().data[0])
    pairs = list(itertools.combinations(ORDER, 2))
    welch, mwu = [], []
    for a, b in pairs:
        t, p = stats.ttest_ind(groups[a], groups[b], equal_var=False)
        diff, lo, hi = welch_ci(groups[a], groups[b])
        welch.append(dict(a=a, b=b, diff=float(diff), ci95=[float(lo), float(hi)], t=float(t), p=float(p), hedges_g=float(hedges_g(groups[a], groups[b]))))
        try:
            u, pu = stats.mannwhitneyu(groups[a], groups[b], alternative="two-sided")
        except ValueError:
            u, pu = float("nan"), float("nan")
        # rank-biserial
        rb = 1 - 2 * u / (len(groups[a]) * len(groups[b]))
        mwu.append(dict(a=a, b=b, U=float(u), p=float(pu), rank_biserial=float(rb)))
    for row, padj in zip(welch, multipletests([r["p"] for r in welch], method="holm")[1]):
        row["p_holm"] = float(padj)
    for row, padj in zip(mwu, multipletests([r["p"] for r in mwu], method="holm")[1]):
        row["p_holm"] = float(padj)
    tukey = []
    for _, r in tdf.iterrows():
        tukey.append(dict(a=r["group1"], b=r["group2"], meandiff_b_minus_a=float(r["meandiff"]),
                          p_adj=float(r["p-adj"]), ci_low=float(r["lower"]), ci_high=float(r["upper"]), reject=bool(r["reject"])))

    res["metrics"][m] = dict(
        groups=desc,
        one_way_anova=dict(F=float(F), df1=k - 1, df2=N - k, p=float(p_anova), eta2=float(eta2), omega2=float(omega2)),
        kruskal_wallis=dict(H=float(H), df=k - 1, p=float(p_kw), epsilon2=float(eps2_kw)),
        levene=dict(W=float(lev_W), p=float(lev_p)),
        shapiro_p=shap,
        two_way_anova_type2=two_way,
        linear_trend_within_soil=slopes,
        tukey_hsd=tukey, welch_holm=welch, mannwhitney_holm=mwu,
    )

pd.DataFrame(summary_rows).to_csv(OUT / "osd750_compost_group_summary.csv", index=False)
(OUT / "osd750_compost_stats.json").write_text(json.dumps(res, indent=1))

# Console summary
for m in METRICS:
    r = res["metrics"][m]
    print(f"\n=== {m}")
    for g, d in r["groups"].items():
        print(f"  {g}: n={d['n']} mean={d['mean']:.2f} sd={d['sd']:.2f} 95%CI [{d['ci95_low']:.2f}, {d['ci95_high']:.2f}]")
    a = r["one_way_anova"]; print(f"  ANOVA F({a['df1']},{a['df2']})={a['F']:.3f} p={a['p']:.5g} eta2={a['eta2']:.3f} omega2={a['omega2']:.3f}")
    kw = r["kruskal_wallis"]; print(f"  KW H({kw['df']})={kw['H']:.3f} p={kw['p']:.5g} eps2={kw['epsilon2']:.3f}")
    print(f"  Levene p={r['levene']['p']:.3f}; Shapiro p: " + ", ".join(f"{g}={p:.2f}" for g, p in r['shapiro_p'].items()))
    for t, v in r["two_way_anova_type2"].items():
        print(f"  2way {t}: F={v['F']:.3f} df={v['df']} p={v['p']:.5g} partial_eta2={v['partial_eta2']:.3f}")
    for s, v in r["linear_trend_within_soil"].items():
        print(f"  slope {s}: {v['slope_per_pct']:.3f} g per 1% compost, 95%CI [{v['ci95'][0]:.3f},{v['ci95'][1]:.3f}] p={v['p']:.4g} R2={v['r2']:.3f}")
    key = [("LMS_00", "LMS_30"), ("LMS_00", "LMS_15"), ("LMS_15", "LMS_30"), ("ADK_00", "LMS_00"), ("ADK_00", "LMS_30"), ("ADK_30", "LMS_30"), ("ADK_00", "ADK_30")]
    for a_, b_ in key:
        t = next(x for x in r["tukey_hsd"] if {x["a"], x["b"]} == {a_, b_})
        w = next(x for x in r["welch_holm"] if {x["a"], x["b"]} == {a_, b_})
        u = next(x for x in r["mannwhitney_holm"] if {x["a"], x["b"]} == {a_, b_})
        sign = 1 if w["a"] == a_ else -1
        print(f"  {a_} vs {b_}: diff={sign*w['diff']:.2f} Welch95CI[{min(sign*w['ci95'][0],sign*w['ci95'][1]):.2f},{max(sign*w['ci95'][0],sign*w['ci95'][1]):.2f}] g={sign*w['hedges_g']:.2f} Welch p={w['p']:.4g} Holm={w['p_holm']:.4g} | Tukey p={t['p_adj']:.4g} | MWU p={u['p']:.4g} Holm={u['p_holm']:.4g} r_rb={sign*u['rank_biserial']:.2f}")
