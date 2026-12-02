"""Download daily weather for many Environment and Climate Change Canada stations.

    python -m water4life.weather --stations stations.txt --out weather/

Pages through the climate-daily collection of the GeoMet OGC API, retries
flaky calls, caches each station as a CSV so reruns skip it, and runs several
stations at once. Used to build the temperature features (which turned out to
add nothing beyond latitude, r = 0.96).
"""
import argparse
import csv
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

API = "https://api.weather.gc.ca/collections/climate-daily/items"
PAGE = 10000
RETRIES = 4


def fetch_station(cid, out_dir, session=requests, start="1960-01-01", end="2024-12-31", sleep=1.0):
    """Download one station. Returns (station_id, row_count) or (station_id, "failed")."""
    out = Path(out_dir) / f"{cid}.csv"
    if out.exists():                      # cached, so reruns skip it
        return cid, "cached"
    rows, offset = [], 0
    while True:                           # page through the results
        for attempt in range(RETRIES):    # retry flaky calls
            try:
                r = session.get(API, timeout=180, params={
                    "CLIMATE_IDENTIFIER": cid, "datetime": f"{start}/{end}",
                    "limit": PAGE, "offset": offset, "f": "json"})
                r.raise_for_status()
                break
            except requests.RequestException:
                if attempt == RETRIES - 1:
                    return cid, "failed"
                time.sleep(sleep * 2 ** attempt)
        page = r.json()["features"]
        rows += [f["properties"] for f in page]
        if len(page) < PAGE:
            break
        offset += PAGE
    save_csv(out, rows)
    return cid, len(rows)


def save_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    keys = sorted({k for r in rows for k in r}) or ["empty"]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def fetch_all(station_ids, out_dir, workers=8, **kw):
    with ThreadPoolExecutor(workers) as pool:   # 8 stations at once
        return list(pool.map(lambda c: fetch_station(c, out_dir, **kw), station_ids))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stations", required=True, help="text file, one climate identifier per line")
    ap.add_argument("--out", default="weather")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    ids = [s.strip() for s in open(a.stations) if s.strip()]
    res = fetch_all(ids, a.out, a.workers)
    failed = [c for c, n in res if n == "failed"]
    print(f"{len(ids) - len(failed)} of {len(ids)} stations downloaded, {len(failed)} failures")


if __name__ == "__main__":
    main()
