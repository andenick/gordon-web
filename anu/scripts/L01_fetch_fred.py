#!/usr/bin/env python3
"""
L01: Fetch all FRED series in the registry via fredgraph.csv (no API key).

Reads:  ../series_registry.json
Writes: ../data/raw/fred/fred_batch_<NN>.csv   (one wide CSV per batch)
        ../data/raw/fred/fred_index.json       (batch -> series-id map)

FRED's fredgraph.csv endpoint is key-free and serves multiple series per
request as one aligned wide CSV (columns: observation_date, ID1, ID2, ...).
Missing observations are marked '.'.

Usage:
    python scripts/L01_fetch_fred.py               # all series
    python scripts/L01_fetch_fred.py --limit 10    # smoke test
    python scripts/L01_fetch_fred.py --ids CPIAUCSL,UNRATE
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
REGISTRY_PATH = PKG / "series_registry.json"
OUT_DIR = PKG / "data" / "raw" / "fred"

FREDGRAPH_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={ids}"
BATCH_SIZE = 25          # series per fredgraph request
PAUSE_SECONDS = 1.0      # politeness delay between requests
RETRIES = 3
USER_AGENT = "gordon-web anu replication package (github.com/andenick/gordon-web)"


def load_registry() -> dict:
    with REGISTRY_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def fred_series_ids(registry: dict) -> list[str]:
    ids = []
    for s in registry["series"]:
        if s["source"]["name"].startswith("FRED") and s["construction"]["method"] == "direct":
            ids.append(s["series_id"])
    return ids


def fetch_batch(ids: list[str]) -> str:
    url = FREDGRAPH_URL.format(ids=",".join(ids))
    last_err = None
    for attempt in range(1, RETRIES + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=120) as resp:
                return resp.read().decode("utf-8")
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
            last_err = e
            wait = 5 * attempt
            print(f"    attempt {attempt}/{RETRIES} failed ({e}); retrying in {wait}s", flush=True)
            time.sleep(wait)
    raise RuntimeError(f"FRED fetch failed for batch after {RETRIES} attempts: {last_err}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limit", type=int, default=0, help="fetch only the first N series (smoke test)")
    ap.add_argument("--ids", type=str, default="", help="comma-separated explicit series ids")
    args = ap.parse_args()

    registry = load_registry()
    ids = fred_series_ids(registry)
    if args.ids:
        ids = [i.strip() for i in args.ids.split(",") if i.strip()]
    if args.limit:
        ids = ids[: args.limit]

    print(f"L01: fetching {len(ids)} FRED series in batches of {BATCH_SIZE}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    index = {}
    ok, fail = 0, 0
    for n_start in range(0, len(ids), BATCH_SIZE):
        batch = ids[n_start : n_start + BATCH_SIZE]
        bnum = n_start // BATCH_SIZE
        out_path = OUT_DIR / f"fred_batch_{bnum:03d}.csv"
        if out_path.exists():
            print(f"  batch {bnum:03d}: cached ({len(batch)} series) - delete to refresh")
            index[str(bnum)] = batch
            ok += len(batch)
            continue
        print(f"  batch {bnum:03d}: {len(batch)} series ...", flush=True)
        try:
            text = fetch_batch(batch)
        except RuntimeError as e:
            print(f"    FAILED: {e}")
            fail += len(batch)
            continue
        header = text.splitlines()[0]
        missing = [i for i in batch if i not in header]
        if missing:
            print(f"    note: FRED returned no column for: {', '.join(missing)}")
        out_path.write_text(text, encoding="utf-8", newline="\n")
        index[str(bnum)] = batch
        ok += len(batch) - len(missing)
        fail += len(missing)
        time.sleep(PAUSE_SECONDS)

    (OUT_DIR / "fred_index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    print(f"L01 done: {ok} series fetched, {fail} missing/failed")
    print(f"  raw output: {OUT_DIR}")
    if fail and not ok:
        print("L01: ERROR - nothing fetched", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
