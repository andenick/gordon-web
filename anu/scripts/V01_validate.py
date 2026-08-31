#!/usr/bin/env python3
"""
V01: Validate the pipeline output against the series_registry.json contract.

Checks (exit non-zero on any FAIL):
  1. Series presence - every registry series expected to be fetchable has data
  2. Count match      - number of distinct fetched series is reported and
                        reconciled against the registry, with every gap named
  3. Unit sanity      - index series > 0; percent series in plausible ranges;
                        ratio series finite and positive; no NaNs masquerading
                        as values in the long table
  4. Coverage         - each fetched series' observed start is not later than
                        the registry start + 24 months, and its observed end is
                        within 18 months of the registry end (sources revise)
  5. No nulls         - series_long.csv has no null values in required columns

The expected-fetchable set excludes series whose construction is documented
elsewhere: BEA-native STAR_* formula series (published data layer, see
dpr/D04), the AIIE cross-section (fetched by L03 to its own CSV), and the
registry's data_unavailable entries (RCPI_NTR, RCPI_ATRR,
STAR_PROFIT_RATE_NFC).

Reads:  ../series_registry.json
        ../data/processed/series_long.csv
        ../data/processed/derived.csv
Writes: ../data/validation/V01_report.json

Usage:
    python scripts/V01_validate.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
REGISTRY_PATH = PKG / "series_registry.json"
LONG = PKG / "data" / "processed" / "series_long.csv"
DERIVED = PKG / "data" / "processed" / "derived.csv"
REPORT_PATH = PKG / "data" / "validation" / "V01_report.json"

REFERENCE_LAYER = {
    "STAR_LABOR_SHARE_CORP_BEA", "STAR_PROFIT_SHARE_NFC", "STAR_PROFIT_SHARE_CORP",
    "STAR_PROFIT_RATE", "STAR_PROFIT_RATE_NFC", "STAR_PRODUCTIVE_LABOR_SHARE",
    "STAR_UNPRODUCTIVE_LABOR_SHARE", "STAR_PRODUCTIVE_EMP", "STAR_UNPRODUCTIVE_EMP",
}
CROSS_SECTIONAL = {"AIIE_NAICS4", "AIOE_SOC"}


def main() -> int:
    with REGISTRY_PATH.open(encoding="utf-8") as f:
        registry = json.load(f)
    series = {s["series_id"]: s for s in registry["series"]}

    failures, warnings = [], []
    if not LONG.exists():
        print("V01 FAIL: data/processed/series_long.csv missing - run the L/P pipeline first",
              file=sys.stderr)
        return 1
    long = pd.read_csv(LONG)

    # ---- check 5: no nulls in required columns
    if long[["series_id", "date", "value"]].isna().any().any():
        failures.append("null values present in series_long.csv required columns")
    else:
        print("check 5 (no nulls): PASS")

    # ---- expected fetchable set
    expected = set()
    for sid, s in series.items():
        if sid in REFERENCE_LAYER or sid in CROSS_SECTIONAL:
            continue
        if s["quality"]["status"] == "known_issues" and sid.startswith("RCPI"):
            continue
        expected.add(sid)

    # ---- merged output = direct fetch + derived
    got = set(long["series_id"])
    if DERIVED.exists():
        got |= set(pd.read_csv(DERIVED)["series_id"])

    # ---- checks 1+2: presence and count
    missing = sorted(expected - got)
    extra = sorted(got - set(series))
    if missing:
        failures.append(f"{len(missing)} expected series have no data (sample: {missing[:10]})")
    else:
        print(f"check 1 (presence): PASS - all {len(expected)} expected series present")
    if extra:
        warnings.append(f"{len(extra)} fetched series not in registry (sample: {extra[:5]})")
    print(f"check 2 (count): registry={len(series)} expected-fetchable={len(expected)} "
          f"fetched={len(got)} ({'PASS' if not missing else 'FAIL'})")

    # ---- checks 3+4 per series
    long["date"] = pd.to_datetime(long["date"], format="mixed")
    unit_fail, cov_warn, cov_fail = 0, [], []
    for sid, grp in long.groupby("series_id"):
        s = series.get(sid)
        if s is None:
            continue
        units = (s.get("units") or "").lower()
        vals = grp["value"]
        if "index" in units and (vals <= 0).any():
            unit_fail += 1
        if "percent" in units:
            # catches both decimal-vs-percent (never exceeds 0.5) and scale blowups
            if vals.abs().max() < 0.5 or vals.abs().max() > 2000:
                unit_fail += 1
        if units == "ratio" and not (vals > 0).all():
            unit_fail += 1
        if units == "binary" and not vals.isin([0, 1]).all():
            unit_fail += 1
        cov = s.get("coverage", {})
        if cov.get("start"):
            slack = pd.Timedelta(days=730) if s["frequency"] == "monthly" else pd.Timedelta(days=1095)
            if grp["date"].min() > pd.Timestamp(cov["start"]) + slack:
                cov_fail.append(sid)
        if cov.get("end"):
            if grp["date"].max() < pd.Timestamp(cov["end"]) - pd.Timedelta(days=550):
                cov_warn.append(sid)
    print(f"check 3 (unit sanity): {'PASS' if unit_fail == 0 else f'FAIL ({unit_fail} series)'}")
    print(f"check 4 (coverage): start-failures={len(cov_fail)}, stale-end warnings={len(cov_warn)}")
    if unit_fail:
        failures.append(f"unit sanity failed for {unit_fail} series")
    if cov_fail:
        failures.append(f"coverage start mismatch for {cov_fail[:10]}")
    if cov_warn:
        warnings.append(f"{len(cov_warn)} series end more than ~18 months before registry end "
                        f"(source revisions/newer fetch windows; sample {cov_warn[:5]})")

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps({
        "registry_series": len(series),
        "expected_fetchable": len(expected),
        "fetched": len(got),
        "missing": missing,
        "extra": extra,
        "unit_failures": unit_fail,
        "coverage_start_failures": cov_fail,
        "coverage_stale_warnings": cov_warn,
        "failures": failures,
        "warnings": warnings,
        "verdict": "PASS" if not failures else "FAIL",
    }, indent=1), encoding="utf-8")

    if failures:
        print(f"V01 FAIL: {len(failures)} failure(s)", file=sys.stderr)
        for f_ in failures:
            print(f"  - {f_}", file=sys.stderr)
        return 1
    for w in warnings:
        print(f"  warn: {w}")
    print(f"V01 PASS (report: {REPORT_PATH})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
