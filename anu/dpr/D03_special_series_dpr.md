# D03: Special Series (AI Exposure; BLS Rent Research Indexes) — Data Provenance Record

## What this covers
Three registry entries that are neither FRED nor BLS-API CPI series:

1. `AIIE_NAICS4` — AI Industry Exposure scores for 250 4-digit NAICS
   industries (cross-sectional, single 2021 vintage).
2. `RCPI_NTR` — BLS research Consumer Price Index for **new tenant rent**
   (R-CPI-NTR), 2005Q1–present, quarterly.
3. `RCPI_ATRR` — BLS research CPI for **all tenant regressed rent**
   (R-CPI-ATR), 1999Q4–present, quarterly.

## Source
### AIIE / AIOE
- **Name**: Felten-Raj-Seamans AI Exposure dataset
- **URL**: https://github.com/AIOE-Data/AIOE (raw XLSX appendix)
- **License**: research dataset; cite
  Felten E, Raj M, Seamans R (2021) "Occupational, industry, and geographic
  exposure to artificial intelligence: A novel dataset and its potential
  uses," *Strategic Management Journal* 42(12):2195–2217
- **Retrieved**: on every run of L03
- **Format**: XLSX → CSV

### R-CPI-NTR / R-CPI-ATR
- **Name**: BLS CPI Research Series
- **URL**: https://www.bls.gov/cpi/research-series/r-cpi-ntr.htm
- **License**: public domain (BLS)
- **Status**: **BLS paused publication in April 2026** (lapse in
  appropriations left CPI Housing Survey data for October 2025 uncollected);
  the last available release is 2025 Q3. BLS also blocks automated downloads
  of the XLSX (HTTP 403 to scripted clients), so the file must be fetched
  manually from the page above.

## Construction method
- `scripts/L03_fetch_specials.py` downloads the AIOE appendix XLSX from the
  GitHub raw URL, locates Appendix B (AIIE by 4-digit NAICS), and writes
  `data/raw/external/aiie_by_naics4.csv`.
- For R-CPI-NTR / R-CPI-ATRR the script prints the documented manual step
  (save the XLSX as `data/raw/external/ntr_atrr.xlsx`) and writes **no
  values**. The registry marks both `data_unavailable`; nothing is
  fabricated in their place.

## Transformations applied
- AIIE: none (scores are used as published; z-score normalized at source).

## Known issues
- `AIIE_NAICS4` is a **cross-sectional** registry entry (no time dimension);
  the anu fetch/validation pipeline treats it as out-of-stream (own CSV, not
  the long time-series table).
- R-CPI resumption: when BLS resumes publication, extend L03 with an XLSX
  parser; the registry entries then flip from `data_unavailable` to active.

## Validation
V01 excludes these IDs from the expected-fetchable time-series set (they are
either cross-sectional or data_unavailable) and names them in the report.
