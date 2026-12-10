"""Download REAL mainnet's public trade tape (newest first, paged back) to data/real_mainnet_trades.json.

    python3 -m lab.real_tape --days 7
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request

B = "https://indexer.api.real.xyz/api/v1"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "real_mainnet_trades.json")


def get(u):
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-client"}), timeout=60) as r:
                return json.load(r)
        except Exception:
            time.sleep(2 + 3 * i)
    raise RuntimeError("fetch failed: " + u)


def save(rows, stop=None):
    if stop is not None:
        rows = [r for r in rows if int(r["created_at_ms"]) >= stop]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    json.dump(rows, open(tmp, "w"))
    os.replace(tmp, OUT)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=float, default=7)
    a = ap.parse_args()
    rows, c, stop = [], None, None
    pages = 0
    while True:
        d = get(f"{B}/trades?p%5Bs%5D=100" + (f"&p%5Bc%5D={c}" if c else ""))
        page = d.get("data", [])
        rows += page
        if page:
            newest = int(rows[0]["created_at_ms"])
            stop = stop or newest - a.days * 86400000
            if int(page[-1]["created_at_ms"]) < stop:
                break
        c = (d.get("pagination") or {}).get("next_cursor")
        if not c:
            break
        pages += 1
        if pages % 100 == 0:  # checkpoint every 10k trades so a timeout keeps what we have
            save(rows)
        if len(rows) % 20000 < 100:
            print(f"{len(rows)} trades, back to {time.strftime('%m-%d %H:%M', time.gmtime(int(rows[-1]['created_at_ms'])/1000))} UTC", file=sys.stderr, flush=True)
    rows = save(rows, stop)
    print(f"saved {len(rows)} trades to {OUT}")


if __name__ == "__main__":
    main()
