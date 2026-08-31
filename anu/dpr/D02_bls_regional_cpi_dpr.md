# D02: BLS Regional CPI Components — Data Provenance Record

## What this covers
The 520 Consumer Price Index component series fetched from the BLS Public
Data API: the national baseline, the 4 Census regions, and 19 major metro
areas (MSAs), each with 10–23 expenditure components (all items, core, food,
shelter, rent, owners' equivalent rent, energy, gasoline, apparel, medical
care, transportation, new/used vehicles, recreation, education, and more).
These populate the registry's `inflation` and `regional_cpi` families — the
backbone of Gordon's regional inflation analytics.

## Source
- **Name**: BLS Public Data API v2 — CPI series (`CUUR*` IDs, not seasonally
  adjusted; index bases 1982-84=100 or Dec 2017=100)
- **URL**: https://api.bls.gov/publicAPI/v2/timeseries/data/
- **Per-series page**: `https://data.bls.gov/timeseries/<SERIES_ID>`
- **Key**: none required (20 series/request, 25 requests/day anonymous);
  set the free `BLS_API_KEY` env var for 50 series/request and 500 requests/day
- **License**: U.S. government work — public domain
- **Retrieved**: on every pipeline run; raw API JSON responses are cached per batch
- **Format**: JSON

## Construction method
1. `scripts/L02_fetch_bls_cpi.py` reads the registry, sorts the 520 series
   IDs, and posts them to the API in batches (years from each series'
   registry coverage).
2. Responses are cached verbatim under `data/raw/bls/bls_cpi_batches/` and
   merged into `data/raw/bls/bls_cpi.csv` (long: `series_id, date, value`).
3. `scripts/P01_harmonize.py` merges them with the FRED block into the
   canonical long table and per-family CSVs.

The registry's coverage for these series begins 2015 — that is the window
the source pipeline fetched (a ~11-year monthly window per series), and this
loader fetches each series' full registered coverage rather than all history.

## Transformations applied
- M13 (annual-average) records are excluded; monthly observations only.
- No interpolation across months where BLS did not publish a component.

## Known issues
- **Anonymous daily limit**: 520 series = 26 key-free requests, one over the
  anonymous 25/day cap. The loader is incremental — run it twice (a day
  apart) to complete, or set `BLS_API_KEY` (free registration) to finish in
  a single run of 11 requests. Exit code 2 signals the limit hit; fetched
  batches are kept.
- MSA-level components have heterogeneous start dates (some Dec 2017 base
  indexes begin 2017-12); the registry records each series' own start.

## Validation
`scripts/V01_validate.py`: presence, count, index positivity (all CPI series
are indexes), coverage-start tolerance of 24 months (monthly frequency).
