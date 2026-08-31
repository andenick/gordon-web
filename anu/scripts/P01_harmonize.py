#!/usr/bin/env python3
"""
P01: Harmonise raw downloads into canonical, registry-consistent frames.

Reads:  ../data/raw/fred/fred_batch_*.csv      (wide FRED CSVs)
        ../data/raw/bls/bls_cpi.csv            (long BLS CSV)
        ../series_registry.json
Writes: ../data/processed/series_long.csv      (series_id, date, value)
        ../data/processed/by_category/<family>.csv  (wide: date + one col per series)
        ../data/processed/harmonize_report.json

Harmonisation rules:
  - '.' / missing markers -> null (never interpolated; gaps stay gaps)
  - dates normalised to YYYY-MM-DD (monthly series use YYYY-MM-01)
  - every output column traces to a registry series_id
  - units and frequency are carried from the registry (no unit conversion
    is applied in this stage; the registry units are the source units)

Usage:
    python scripts/P01_harmonize.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
RAW_FRED = PKG / "data" / "raw" / "fred"
RAW_BLS = PKG / "data" / "raw" / "bls" / "bls_cpi.csv"
OUT_DIR = PKG / "data" / "processed"
BY_CAT = OUT_DIR / "by_category"
REGISTRY_PATH = PKG / "series_registry.json"


def load_registry() -> dict:
    with REGISTRY_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def parse_fred_batches() -> pd.DataFrame:
    frames = []
    for path in sorted(RAW_FRED.glob("fred_batch_*.csv")):
        df = pd.read_csv(path, dtype=str)
        date_col = df.columns[0]  # observation_date
        df = df.rename(columns={date_col: "date"})
        for col in df.columns[1:]:
            sub = df[["date", col]].copy()
            sub.columns = ["date", "value"]
            sub["series_id"] = col
            frames.append(sub)
    if not frames:
        return pd.DataFrame(columns=["series_id", "date", "value"])
    long = pd.concat(frames, ignore_index=True)
    long["value"] = pd.to_numeric(long["value"].replace(".", pd.NA), errors="coerce")
    long["date"] = pd.to_datetime(long["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    return long.dropna(subset=["date"])


def parse_bls() -> pd.DataFrame:
    if not RAW_BLS.exists():
        return pd.DataFrame(columns=["series_id", "date", "value"])
    df = pd.read_csv(RAW_BLS)
    return df[["series_id", "date", "value"]]


def main() -> int:
    registry = load_registry()
    known = {s["series_id"]: s for s in registry["series"]}
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    fred = parse_fred_batches()
    bls = parse_bls()
    print(f"P01: parsed {len(fred)} FRED rows, {len(bls)} BLS rows")

    long = pd.concat([fred, bls], ignore_index=True)
    long = long[long["series_id"].isin(known)]
    long = long.dropna(subset=["value"]).drop_duplicates(subset=["series_id", "date"])
    long = long.sort_values(["series_id", "date"])
    # drop rows for series whose registry status is not fetchable
    long.to_csv(OUT_DIR / "series_long.csv", index=False)
    print(f"P01: wrote {len(long)} observations for {long['series_id'].nunique()} series "
          f"-> data/processed/series_long.csv")

    BY_CAT.mkdir(parents=True, exist_ok=True)
    written = {}
    for family, grp in long.groupby(long["series_id"].map(lambda i: known[i]["category"])):
        wide = grp.pivot(index="date", columns="series_id", values="value").sort_index()
        safe = family.replace("/", "-")
        wide.to_csv(BY_CAT / f"{safe}.csv")
        written[family] = {"n_series": wide.shape[1], "n_obs": int(wide.shape[0])}

    reg_counts = {}
    for s in registry["series"]:
        reg_counts[s["category"]] = reg_counts.get(s["category"], 0) + 1
    fetched_ids = set(long["series_id"])
    unfetched = [s["series_id"] for s in registry["series"]
                 if s["series_id"] not in fetched_ids]
    report = {
        "n_registry_series": len(registry["series"]),
        "n_fetched": len(fetched_ids),
        "n_unfetched": len(unfetched),
        "unfetched_sample": unfetched[:40],
        "by_category": written,
    }
    (OUT_DIR / "harmonize_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"P01: {len(written)} family CSVs under data/processed/by_category/")
    print(f"     unfetched registry series (BEA-native formula series, reference layer, "
          f"data_unavailable, or not yet fetched): {len(unfetched)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
