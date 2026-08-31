# D01: FRED Macro Core — Data Provenance Record

## What this covers
The 599 directly-fetched Federal Reserve Economic Data (FRED) series in the
registry: inflation (CPI, PCE), employment and unemployment (including all 51
state series), state GDP, interest rates, GDP growth, trade, housing, fiscal,
money & banking, credit, and the JOLTS block — every family where the source
pipeline pulled a public FRED series by ID.

## Source
- **Name**: FRED, Federal Reserve Economic Data (Federal Reserve Bank of St. Louis)
- **URL**: https://fred.stlouisfed.org/
- **Per-series page**: `https://fred.stlouisfed.org/series/<SERIES_ID>`
- **Fetch endpoint used**: `https://fred.stlouisfed.org/graph/fredgraph.csv?id=<ID1,ID2,...>` (key-free)
- **License**: FRED terms of use — https://fred.stlouisfed.org/legal/ (redistribution of fetched values is permitted with attribution)
- **Retrieved**: regenerated on every pipeline run; registry coverage fields record the vintage observed at the last internal refresh (2026)
- **Format**: CSV (aligned wide; missing observations marked `.`)

## Construction method
1. `scripts/L01_fetch_fred.py` reads the registry, batches the 599 FRED
   series IDs 25 per request, and saves each `fredgraph.csv` response under
   `data/raw/fred/`.
2. `scripts/P01_harmonize.py` unpivots the wide CSVs to a long table
   (`series_id, date, value`), converts `.` to null, normalises dates to
   `YYYY-MM-DD`, drops rows for IDs not in the registry, and writes
   per-family wide CSVs under `data/processed/by_category/`.

No unit conversion, interpolation, or seasonal adjustment is applied: the
registry's `units` and `seasonally_adjusted` fields are the source's own.

## Transformations applied
- wide-to-long unpivot only (`.` → null). Gaps stay gaps.

## Known issues
- FRED series are revised (vintages differ); the registry `coverage.end`
  reflects the last internal refresh, not the current FRED release.
- A handful of very long daily/weekly series can be large; batching keeps
  requests small and each batch is cached, so re-runs only refresh what is
  missing (delete a batch file to refresh it).

## Validation
`scripts/V01_validate.py` checks: presence of every expected fetchable series,
count reconciliation against the registry, index positivity, percent-range
sanity (catches decimal-vs-percent scale errors), and coverage start/end
against the registry with documented tolerances.
