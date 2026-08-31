# Anu Replication Package — Gordon (StarCruiser)

Public, self-contained replication package for the Gordon dataset: US
employment & inflation on BLS / BEA / Federal Reserve primary data.

- **1,135 series** across **32 families** — see `series_registry.json`
  (the canonical data contract)
- **Fetch-first, key-free**: FRED via `fredgraph.csv`, BLS via the Public
  Data API v2 (anonymous tier works; free key recommended)
- **Validated**: `scripts/V01_validate.py` gates the output against the
  registry contract and exits non-zero on failure
- **Documented**: per-family provenance records in `dpr/`

## Reproduce

```bash
pip install -r requirements.txt
make all          # or follow scripts/README.md step by step
```

Output lands in `data/` (git-ignored): raw source responses under
`data/raw/`, the canonical long table and per-family CSVs under
`data/processed/`, the validation report under `data/validation/`.

## Layout

```
anu/
  series_registry.json   1,135 series, 32 families (canonical contract)
  scripts/               L01-L03 loaders, P01-P02 processors, V01 validator
  dpr/                   D01-D05 data provenance records
  data/                  produced by the scripts (git-ignored)
```

## Licenses / attribution

Code in this package: MIT (repository LICENSE). Source data terms: FRED
(St. Louis Fed) terms of use; BLS and BEA are U.S. public domain; the AIIE
scores require citing Felten, Raj & Seamans (2021), SMJ 42(12):2195–2217.
See `dpr/` for per-source details.
