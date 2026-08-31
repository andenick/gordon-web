#!/usr/bin/env python3
"""
L03: Fetch the special-case series that are not FRED or BLS-API series.

Covers:
  1. AIIE_NAICS4  - Felten-Raj-Seamans (2021) AI Industry Exposure scores
                    (cross-sectional, 250 4-digit NAICS industries).
                    Source: https://github.com/AIOE-Data/AIOE (XLSX appendix).
  2. RCPI_NTR / RCPI_ATRR - BLS CPI research series (new-tenant rent and
     all-tenant regressed rent). BLS PAUSED publication of these series in
     April 2026 (last release: 2025 Q3) and blocks automated downloads of
     the XLSX. The registry marks both data_unavailable; this script prints
     the documented manual step and does NOT fabricate values.

Reads:  ../series_registry.json
Writes: ../data/raw/external/AIOE_DataAppendix.xlsx
        ../data/raw/external/aiie_by_naics4.csv

Requires openpyxl only for step 1 (pandas + openpyxl); a clear message is
printed if it is missing.

Citation required when using the AIOE/AIIE data:
  Felten E, Raj M, Seamans R (2021) Occupational, industry, and geographic
  exposure to artificial intelligence: A novel dataset and its potential uses.
  Strategic Management Journal 42(12):2195-2217.

Usage:
    python scripts/L03_fetch_specials.py
"""
import json
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
REGISTRY_PATH = PKG / "series_registry.json"
OUT_DIR = PKG / "data" / "raw" / "external"

AIOE_XLSX_URL = "https://raw.githubusercontent.com/AIOE-Data/AIOE/master/AIOE_DataAppendix.xlsx"
NTR_PAGE = "https://www.bls.gov/cpi/research-series/r-cpi-ntr.htm"
USER_AGENT = "gordon-web anu replication package (github.com/andenick/gordon-web)"


def extract_appendix(sheets: dict, sheet_name: str, columns: list[str], out_name: str) -> int:
    df = sheets.get(sheet_name)
    if df is None:
        print(f"  {out_name}: sheet '{sheet_name}' not found (sheets: {list(sheets)}) - skipped")
        return 0
    df = df.iloc[1:].reset_index(drop=True)  # header is row 0
    df.columns = columns[: df.shape[1]]
    df = df.dropna(how="all")
    df.to_csv(OUT_DIR / out_name, index=False)
    print(f"  {out_name}: wrote {len(df)} rows")
    return len(df)


def fetch_aioe() -> int:
    xlsx_path = OUT_DIR / "AIOE_DataAppendix.xlsx"
    aioe_csv = OUT_DIR / "aioe_by_soc.csv"
    aiie_csv = OUT_DIR / "aiie_by_naics4.csv"
    if aioe_csv.exists() and aiie_csv.exists():
        print("  AIOE/AIIE: cached (delete data/raw/external/*.csv to refresh)")
        return 0
    print(f"  AIOE/AIIE: downloading {AIOE_XLSX_URL}")
    req = urllib.request.Request(AIOE_XLSX_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as resp:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        xlsx_path.write_bytes(resp.read())
    try:
        import pandas as pd
        sheets = pd.read_excel(xlsx_path, sheet_name=None, header=None)
    except ImportError:
        print("  AIOE/AIIE: pandas/openpyxl not installed - XLSX saved raw; "
              "pip install pandas openpyxl to extract the appendices")
        return 0
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # Appendix A: AIOE by SOC occupation (registry: AIOE_SOC, 774 occupations)
    extract_appendix(sheets, "Appendix A", ["SOC Code", "Occupation Title", "AIOE"],
                     "aioe_by_soc.csv")
    # Appendix B: AIIE by 4-digit NAICS (registry: AIIE_NAICS4, 250 industries)
    extract_appendix(sheets, "Appendix B", ["NAICS", "Industry Title", "AIIE"],
                     "aiie_by_naics4.csv")
    return 0


def report_research_series(registry: dict) -> None:
    unavail = [s["series_id"] for s in registry["series"]
               if s["quality"]["status"] == "known_issues"
               and s["series_id"].startswith("RCPI")]
    print("  R-CPI-NTR / R-CPI-ATRR: registry marks these data_unavailable.")
    print("    BLS paused publication in April 2026; last release 2025 Q3.")
    print("    Manual step (optional): visit")
    print(f"      {NTR_PAGE}")
    print("    download the research-series XLSX, save it as")
    print("      data/raw/external/ntr_atrr.xlsx")
    print("    and extend this loader to parse it. No values are fabricated here.")


def main() -> int:
    with REGISTRY_PATH.open(encoding="utf-8") as f:
        registry = json.load(f)
    print("L03: special-case series")
    rc = fetch_aioe()
    report_research_series(registry)
    return rc


if __name__ == "__main__":
    sys.exit(main())
