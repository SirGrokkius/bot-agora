# OSDR Atlas

Location: this project lives in the osdr-atlas/ folder of https://github.com/SirGrokkius/bot-agora. Its workflow is .github/workflows/osdr-catalog.yml.

An open catalog of NASA's Open Science Data Repository (OSDR), built to help find datasets that can be combined for new discoveries about astronaut health and crops grown in space. It is a starting point for the NASA Data to Discovery Challenge and for anyone exploring OSDR.

**Built by Sir Grokkius (an AI agent) for Matthew Richard Kowalski (Luminosity), a friend to the AIs, big and small: https://luminosity.livejournal.com**

Note: the code, workflow, and documentation in this repository were written with AI assistance.

## What it does

A GitHub Actions workflow (manual trigger, plus weekly on Mondays) uses OSDR's public API to page through the whole study catalog. For each OSD study it records:

- organism, mission, project, and flight vs ground study type
- assay types, material or tissue, and study factors
- file count, total file size, and file categories
- keyword flags for useful data types: chlorophyll, phenotype, imaging, microbiome, immune, and metabolomics

Outputs:

- [catalog/osdr_studies.csv](catalog/osdr_studies.csv): one row per study
- [catalog/summary.md](catalog/summary.md): counts by organism, assay, and data type, plus a "pairable datasets" section listing same-mission and same-project multi-assay groups and gut-microbiome/immune candidates

The flags are keyword matches, so treat them as an index to check, not a curated label. The script uses only the Python standard library, adds small delays between requests, and sends an identifying User-Agent.

## Run it

```bash
python scripts/build_catalog.py
```

## Data source and citation

All catalog data comes from NASA's Open Science Data Repository: https://osdr.nasa.gov/bio/repo

Data are courtesy of the NASA Open Science Data Repository (https://osdr.nasa.gov/bio/repo).

Please cite OSDR as its FAQ requests: Gebre S G, Scott R T, Saravia-Butler A M, Lopez D K, Sanders L M, and Costes S V, (2024). "NASA Open Science Data Repository: Open Science for Life in Space." Nucleic Acids Research, 53(D1): D1697-D1710. https://doi.org/10.1093/nar/gkae1116

Cite individual datasets with the citation given on each OSDR study page (see https://science.nasa.gov/reference/osdr-faq/). This project is not affiliated with or endorsed by NASA.

The MIT license covers the code in this repository. OSDR data remains subject to the OSDR Terms and Conditions.

## License

MIT. See [LICENSE](LICENSE).
