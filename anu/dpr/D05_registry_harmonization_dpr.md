# D05: Registry, Harmonisation and Validation — Data Provenance Record

## What this covers
The canonical `series_registry.json`, the harmonisation stage (P01), and the
validation gate (V01) that together define this package's data contract.

## Source
- **Registry origin**: generated from the project's working series registry
  (1,135 series; vintage 2026-07-07 working tree) into the public schema:
  per-series `series_id`, `title`, `category`, `source{name,url,series_url,license,fetch}`,
  `construction{method,scripts,transformations}`, `units`, `frequency`,
  `coverage{start,end}`, `quality{status,notes}` — plus a family summary.
- **No workspace dependency**: every path inside the package is relative;
  the registry carries public URLs only.

## Construction method
```
L01_fetch_fred.py   ─┐
L02_fetch_bls_cpi.py ─┼─► data/raw/…            (verbatim source responses, cached)
L03_fetch_specials.py─┘
        │
        ▼
P01_harmonize.py  ─► data/processed/series_long.csv      (canonical long table)
                     data/processed/by_category/<family>.csv (wide per family)
        │
        ▼
P02_derived.py    ─► data/processed/derived.csv           (formula series)
        │
        ▼
V01_validate.py   ─► data/validation/V01_report.json      (gate; non-zero exit on FAIL)
```

Registry → pipeline binding:
- `construction.scripts` names the exact public script(s) that produce each
  series; BEA-native/reference-layer entries list none and point to D04.
- `coverage` is the source-observed window at the last internal registry
  refresh (2026); a fresh fetch will typically extend it.

## Transformations applied
- Harmonisation only: `.`/blank → null; dates to `YYYY-MM-DD`; wide↔long
  pivots. **No interpolation, no unit conversion, no synthetic fill** —
  missing data stays missing.

## Known issues
- The registry `coverage.end` lags the live sources (documents the internal
  refresh vintage); V01 warns rather than fails when fetched data ends
  earlier than the registry end by more than ~18 months, and fails when a
  series starts materially late.
- 9 reference-layer heterodox series + 1 cross-section + 3 data_unavailable
  entries are excluded from the fetchable contract (see D03/D04).

## Validation (the gate)
V01 enforces, per the package contract:
1. every expected-fetchable registry series is present in the output;
2. count reconciliation (registry vs fetched, gaps named);
3. unit sanity (index>0; percent series must not be decimal-scaled or blown
   up; ratios positive; binary in {0,1});
4. coverage vs registry (start tolerance 24/36 months by frequency; stale
   end = warning);
5. no nulls in the long table's required columns.

Exit code is non-zero on any failure; the JSON report records everything.
