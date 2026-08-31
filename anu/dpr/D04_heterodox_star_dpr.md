# D04: Heterodox STAR Series — Data Provenance Record

## What this covers
The registry's eleven STAR_* series: the classical/heterodox labour-share,
profit-share and profit-rate aggregates, plus the vacancy/unemployment ratio
and real-earnings construct.

Two of them are reproduced end-to-end by this package's fetch pipeline:

| series | formula (verbatim from the registry) | scripts |
|---|---|---|
| `STAR_VU_RATIO` | `JTSJOL (job openings, thousands) / UNEMPLOY (unemployment level, thousands)` | L01 → P02 |
| `STAR_REAL_AHE_YOY` | `YoY of (CES0500000003 avg hourly earnings / CPIAUCSL * 100)` | L01 → P02 |

The remaining nine are **BEA-native or classification-native** constructions
that this public package documents but does not recompute:

| series | source | construction |
|---|---|---|
| `STAR_LABOR_SHARE_CORP_BEA` | BEA NIPA Table 1.14 | corporate-business labour share from NIPA components |
| `STAR_PROFIT_SHARE_NFC` | BEA NIPA Table 1.14 | nonfinancial-corporate profit share (markup proxy) |
| `STAR_PROFIT_SHARE_CORP` | BEA NIPA Table 1.14 | total-corporate profit share |
| `STAR_PROFIT_RATE` | BEA NIPA T1.14 + Fixed Assets T3.1ESI | corporate profits / private net capital stock |
| `STAR_PROFIT_RATE_NFC` | BEA | **not constructed** — registry status `data_unavailable` (sector-matched capital stock not built) |
| `STAR_PRODUCTIVE_LABOR_SHARE`, `STAR_UNPRODUCTIVE_LABOR_SHARE`, `STAR_PRODUCTIVE_EMP`, `STAR_UNPRODUCTIVE_EMP` | Shaikh–Tonak classification over BLS CES | productive/unproductive employment split per Shaikh & Tonak (1994), *Measuring the Wealth of Nations* |

## Source
- **BEA NIPA Table 1.14** (gross value added, compensation, profits by sector):
  https://apps.bea.gov/iTable/ — API at https://apps.bea.gov/api/ (free key)
- **BEA Fixed Assets Table 3.1ESI** (net capital stock):
  https://apps.bea.gov/iTable/ (Fixed Assets section)
- **BLS Current Employment Statistics** (employment by industry):
  https://www.bls.gov/ces/
- **FRED** for the two FRED-mirrorable constructs:
  https://fred.stlouisfed.org/ (JTSJOL, UNEMPLOY, CES0500000003, CPIAUCSL)
- **Licenses**: BEA/BLS = U.S. public domain; FRED per its terms of use.

## Construction method (published values)
The repository ships the built values and full per-series provenance notes in
`Technical/data_layer/` — `heterodox_chopped.csv`,
`data/int-data/heterodox/heterodox_macro_annual.csv`,
`productive_unproductive_annual.csv`, and `docs/series/STAR_*_DPR.md`. Those
notes state, per series, the exact NIPA line items, the annualisation, and
the Shaikh–Tonak industry classification used.

To recompute from primary sources: obtain NIPA T1.14 and Fixed Assets 3.1ESI
from the BEA API (free key), BLS CES industry employment from
https://download.bls.gov/pub/time.series/ce/ (bulk flat files), and apply the
formulas in the shipped DPR notes. The BEA-native formula series are marked
`construction: "formula"` in the registry with their component sources; the
reference-layer values remain the shipped data layer.

## Transformations applied
- `STAR_VU_RATIO`: inner join on monthly dates; ratio of levels.
- `STAR_REAL_AHE_YOY`: deflate nominal AHE by CPI (×100), then 12-month
  growth ×100 (percent). No interpolation across missing months.

## Known issues
- `STAR_PROFIT_RATE_NFC` is honestly absent (data_unavailable) — the
  sector-matched NFC capital stock was never constructed.
- Shaikh–Tonak classification is a 1994 taxonomy applied to modern NAICS
  industry detail; the shipped notes document the mapping caveats.

## Validation
V01 excludes the nine reference-layer IDs from the expected-fetchable set
and reports them as `reference_layer`. The two computed series are validated
like any other: ratio positivity, coverage, count.
