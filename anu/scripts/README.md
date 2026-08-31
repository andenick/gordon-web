# Reproducing Gordon Data

Self-contained Anu replication package for the Gordon (StarCruiser) US
employment & inflation dataset: **1,135 registered series** across 32
families, fetched from public sources (FRED, BLS, BEA, and the
Felten-Raj-Seamans AI exposure dataset).

## Prerequisites
- Python 3.10+
- `pip install -r ../requirements.txt` (pandas, requests; openpyxl optional for the AIIE appendix)

## API keys
No key is required for the main path:

| Source | Key? | Notes |
|---|---|---|
| FRED | **none** | fetched via the key-free `fredgraph.csv` endpoint |
| BLS API | none / optional | anonymous tier is 20 series/request and 25 requests/day; the 520 BLS CPI series need 26 anonymous requests, so either re-run the next day (the loader is incremental) or set the free `BLS_API_KEY` (https://data.bls.gov/registrationEngine/) to finish in one run |
| BEA | not needed here | only used by the reference-layer heterodox series (see `../dpr/D04_heterodox_star_dpr.md`) |

## Quick start
```bash
cd anu/
python scripts/L01_fetch_fred.py      # 599 FRED series (key-free, ~25 batches)
python scripts/L02_fetch_bls_cpi.py   # 520 BLS CPI series (incremental)
python scripts/L03_fetch_specials.py  # AIIE appendix; documents R-CPI status
python scripts/P01_harmonize.py       # canonical long table + per-family CSVs
python scripts/P02_derived.py         # formula series (V/U ratio, real AHE YoY)
python scripts/V01_validate.py        # gate: exits non-zero on any failure
```

Or `make all` from `anu/`.

## What you get
- `data/processed/series_long.csv` — every fetched observation
  (`series_id, date, value`), matching `series_registry.json`
- `data/processed/by_category/<family>.csv` — one wide CSV per series family
- `data/processed/derived.csv` — the computed formula series
- `data/validation/V01_report.json` — validation verdict

## Smoke test first?
```bash
python scripts/L01_fetch_fred.py --limit 5
python scripts/L02_fetch_bls_cpi.py --limit 20
python scripts/P01_harmonize.py && python scripts/P02_derived.py
python scripts/V01_validate.py   # will report missing series (expected on a smoke run)
```

## Scope and honesty rules
- No synthetic values, no interpolation, no proxy substitutions. Missing
  data stays missing (`.` → null).
- 9 heterodox BEA/classification-native series and the AIIE cross-section
  are handled per `../dpr/`; 3 registry entries are honestly
  `data_unavailable` (BLS paused R-CPI publication in April 2026).
- Every cached raw response can be deleted to force a refresh; batches are
  skipped when already on disk.
