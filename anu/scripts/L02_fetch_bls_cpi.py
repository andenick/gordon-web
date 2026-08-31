#!/usr/bin/env python3
"""
L02: Fetch all BLS CPI series in the registry via the BLS Public Data API v2.

Reads:  ../series_registry.json
Writes: ../data/raw/bls/bls_cpi_batches/batch_<NN>.json  (raw API responses)
        ../data/raw/bls/bls_cpi.csv                       (long: series_id, date, value)
        ../data/raw/bls/bls_cpi_index.json                (fetch state, for resume)

All series here are Consumer Price Index components (national, 4 Census
regions, and 19 MSAs; indexes on a 1982-84=100 or Dec 2017=100 base).

Rate limits (BLS v2, https://api.bls.gov/developers/):
  - WITHOUT a key: 20 series per request, 25 requests per day
  - WITH a free registered key (env var BLS_API_KEY): 50 series per request,
    500 requests per day

The registry contains 520 BLS series = 26 key-free requests, i.e. ONE over
the anonymous daily limit. The loader is therefore INCREMENTAL: batches that
already exist on disk are skipped, so a second run the next day completes the
remaining batch. With BLS_API_KEY set, a single run fetches everything
(11 requests). The registry's own coverage for these series begins 2015
(that is the window the source pipeline fetched), and this loader fetches
each series' full registered coverage.

BLS data are U.S. government works (public domain).

Usage:
    python scripts/L02_fetch_bls_cpi.py              # incremental fetch
    python scripts/L02_fetch_bls_cpi.py --limit 20   # smoke test (1 request)
    python scripts/L02_fetch_bls_cpi.py --refresh    # ignore cache, refetch all
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
REGISTRY_PATH = PKG / "series_registry.json"
OUT_DIR = PKG / "data" / "raw" / "bls"
BATCH_DIR = OUT_DIR / "bls_cpi_batches"

BLS_API_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
USER_AGENT = "gordon-web anu replication package (github.com/andenick/gordon-web)"


def load_registry() -> dict:
    with REGISTRY_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def bls_series(registry: dict) -> dict:
    """series_id -> (start_year, end_year) for every BLS-API series."""
    out = {}
    for s in registry["series"]:
        if not s["source"]["name"].startswith("BLS Public Data API"):
            continue
        cov = s.get("coverage", {})
        start = int(cov.get("start", "2015")[:4])
        end = int(cov.get("end", "2026")[:4])
        out[s["series_id"]] = (start, end)
    return out


def post_api(series_ids: list[str], start: int, end: int, api_key: str | None) -> dict:
    payload: dict = {"seriesid": series_ids, "startyear": str(start), "endyear": str(end)}
    headers = {"Content-Type": "application/json", "User-Agent": USER_AGENT}
    if api_key:
        payload["registrationkey"] = api_key
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(BLS_API_URL, data=data, headers=headers, method="POST")
    last_err = None
    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
            last_err = e
            time.sleep(5 * attempt)
    raise RuntimeError(f"BLS API request failed after retries: {last_err}")


def observations_to_rows(resp: dict) -> list[tuple]:
    rows = []
    for s in resp.get("Results", {}).get("series", []):
        sid = s["seriesID"]
        for obs in s.get("data", []):
            if not obs.get("period", "").startswith("M"):
                continue  # monthly only (annual averages M13 excluded to match registry coverage)
            date = f"{obs['year']}-{obs['period'][1:]}-01"  # monthly -> first of month
            value = obs["value"]
            if value in ("", None):
                continue
            rows.append((sid, date, float(value)))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limit", type=int, default=0, help="fetch only the first N series (smoke test)")
    ap.add_argument("--refresh", action="store_true", help="ignore cached batches and refetch")
    args = ap.parse_args()

    api_key = os.environ.get("BLS_API_KEY", "").strip() or None
    per_req = 50 if api_key else 20
    registry = load_registry()
    targets = bls_series(registry)
    ids = sorted(targets)
    if args.limit:
        ids = ids[: args.limit]

    print(f"L02: fetching {len(ids)} BLS CPI series, {per_req} per request "
          f"({'key registered' if api_key else 'anonymous; set BLS_API_KEY for 50/req and 500 req/day'})")
    BATCH_DIR.mkdir(parents=True, exist_ok=True)

    all_rows: list[tuple] = []
    fetched, cached, missing, daily_limited = 0, 0, [], False

    for n_start in range(0, len(ids), per_req):
        batch = ids[n_start : n_start + per_req]
        bnum = n_start // per_req
        raw_path = BATCH_DIR / f"batch_{bnum:03d}.json"
        if raw_path.exists() and not args.refresh:
            resp = json.loads(raw_path.read_text(encoding="utf-8"))
            cached += 1
        else:
            start = min(targets[i][0] for i in batch)
            end = max(targets[i][1] for i in batch)
            print(f"  batch {bnum:03d}: {len(batch)} series, {start}-{end} ...", flush=True)
            try:
                resp = post_api(batch, start, end, api_key)
            except RuntimeError as e:
                print(f"    FAILED: {e}")
                missing.extend(batch)
                continue
            if resp.get("status") != "REQUEST_SUCCEEDED":
                msgs = "; ".join(resp.get("message", []))
                print(f"    API status {resp.get('status')}: {msgs}")
                if "exceed" in msgs.lower() or resp.get("status") == "REQUEST_NOT_PROCESSED":
                    daily_limited = True
                    break
                missing.extend(batch)
                continue
            raw_path.write_text(json.dumps(resp), encoding="utf-8")
            fetched += 1
            time.sleep(1.0)

        rows = observations_to_rows(resp)
        all_rows.extend(rows)
        got = {r[0] for r in rows}
        missing.extend(i for i in batch if i not in got)

    # merge with previously cached batches' rows (resume support)
    long_csv = OUT_DIR / "bls_cpi.csv"
    if cached and long_csv.exists():
        import csv
        with long_csv.open(encoding="utf-8") as f:
            for row in csv.reader(f):
                if row and row[0] != "series_id":
                    all_rows.append((row[0], row[1], float(row[2])))

    dedup = {}
    for sid, date, val in all_rows:
        dedup[(sid, date)] = val
    all_rows = sorted((sid, date, val) for (sid, date), val in dedup.items())

    with long_csv.open("w", encoding="utf-8", newline="\n") as f:
        f.write("series_id,date,value\n")
        for sid, date, val in all_rows:
            f.write(f"{sid},{date},{val}\n")
    (OUT_DIR / "bls_cpi_index.json").write_text(
        json.dumps({"n_series_written": len({r[0] for r in all_rows}),
                    "n_obs": len(all_rows),
                    "daily_limited": daily_limited,
                    "missing": sorted(set(missing))}, indent=1),
        encoding="utf-8")

    print(f"L02 done: {len(all_rows)} observations for {len({r[0] for r in all_rows})} series "
          f"({fetched} batches fetched, {cached} cached)")
    if missing:
        uniq = sorted(set(missing))
        print(f"  series with no data yet: {len(uniq)}")
    if daily_limited:
        print("L02: BLS anonymous daily request limit reached. Re-run tomorrow to continue "
              "(batches already on disk are kept), or set BLS_API_KEY (free) to finish in one run.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
