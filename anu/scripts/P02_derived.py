#!/usr/bin/env python3
"""
P02: Construct the registry's formula series from fetched components.

Implemented formulas (components are themselves registry series, fetched by
L01; each formula is taken verbatim from the registry entry):

  STAR_VU_RATIO     = JTSJOL / UNEMPLOY
                      (job openings level, thousands / unemployment level,
                       thousands; monthly, ratio)

  STAR_REAL_AHE_YOY = 100 * YoY growth of (CES0500000003 / CPIAUCSL * 100)
                      (real average hourly earnings, percent)

NOT implemented here (documented in dpr/D04_heterodox_star_dpr.md):
  the eight BEA-native STAR_* shares and rates, which require BEA NIPA
  Table 1.14 and Fixed Assets Table 3.1ESI (free BEA_API_KEY) plus the
  Shaikh-Tonak productive/unproductive classification of BLS CES industries.
  Those series ship as built values in the repository's published data layer
  (Technical/data_layer/) with per-series DPRs; this script does not attempt
  them and never fabricates substitutes.

Reads:  ../data/processed/series_long.csv
Writes: ../data/processed/derived.csv   (series_id, date, value)
        ../data/processed/derived_report.json

Usage:
    python scripts/P02_derived.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
LONG = PKG / "data" / "processed" / "series_long.csv"
OUT = PKG / "data" / "processed" / "derived.csv"
REPORT = PKG / "data" / "processed" / "derived_report.json"

FORMULAS = {
    "STAR_VU_RATIO": {
        "components": ["JTSJOL", "UNEMPLOY"],
        "expression": "JTSJOL / UNEMPLOY",
    },
    "STAR_REAL_AHE_YOY": {
        "components": ["CES0500000003", "CPIAUCSL"],
        "expression": "100 * 12-month growth of (CES0500000003 / CPIAUCSL * 100)",
    },
}


def wide(long: pd.DataFrame, sid: str) -> pd.Series:
    sub = long[long["series_id"] == sid].set_index("date")["value"]
    sub.index = pd.to_datetime(sub.index)
    return sub.sort_index()


def compute_vu(long: pd.DataFrame) -> pd.Series | None:
    jo = wide(long, "JTSJOL")
    un = wide(long, "UNEMPLOY")
    if jo.empty or un.empty:
        return None
    df = pd.concat([jo.rename("jo"), un.rename("un")], axis=1, join="inner")
    return (df["jo"] / df["un"]).dropna()


def compute_real_ahe_yoy(long: pd.DataFrame) -> pd.Series | None:
    ahe = wide(long, "CES0500000003")
    cpi = wide(long, "CPIAUCSL")
    if ahe.empty or cpi.empty:
        return None
    df = pd.concat([ahe.rename("ahe"), cpi.rename("cpi")], axis=1, join="inner")
    real = df["ahe"] / df["cpi"] * 100.0
    yoy = 100.0 * (real / real.shift(12) - 1.0)
    return yoy.dropna()


def main() -> int:
    if not LONG.exists():
        print("P02: data/processed/series_long.csv not found - run L01/L02 and P01 first",
              file=sys.stderr)
        return 1
    long = pd.read_csv(LONG)
    results, report = [], {}

    for sid, spec in FORMULAS.items():
        if sid == "STAR_VU_RATIO":
            series = compute_vu(long)
        else:
            series = compute_real_ahe_yoy(long)
        if series is None or series.empty:
            print(f"  {sid}: components missing (need {', '.join(spec['components'])}) - skipped, "
                  "no values written")
            report[sid] = {"status": "components_missing", **spec}
            continue
        out = series.reset_index()
        out.columns = ["date", "value"]
        out["date"] = out["date"].dt.strftime("%Y-%m-%d")
        out.insert(0, "series_id", sid)
        results.append(out)
        report[sid] = {"status": "ok", "n_obs": len(out),
                       "start": out["date"].min(), "end": out["date"].max(), **spec}
        print(f"  {sid}: {len(out)} obs ({out['date'].min()} .. {out['date'].max()}) via {spec['expression']}")

    if results:
        pd.concat(results, ignore_index=True).to_csv(OUT, index=False)
        print(f"P02: wrote {OUT.name}")
    report["not_implemented_here"] = [
        "STAR_LABOR_SHARE_CORP_BEA", "STAR_PROFIT_SHARE_NFC", "STAR_PROFIT_SHARE_CORP",
        "STAR_PROFIT_RATE", "STAR_PROFIT_RATE_NFC", "STAR_PRODUCTIVE_LABOR_SHARE",
        "STAR_UNPRODUCTIVE_LABOR_SHARE", "STAR_PRODUCTIVE_EMP", "STAR_UNPRODUCTIVE_EMP",
    ]
    REPORT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
