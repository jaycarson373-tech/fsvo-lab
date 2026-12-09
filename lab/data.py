"""Download and cache 1m perp candles from Binance's public data archive (no key needed).

    python3 -m lab.data BTC ETH SOL --months 12

Cache: data/<COIN>_1m.pkl (git-ignored). Monthly files for full months, daily files for the
current month. Candles are Binance USD-M perps (BTCUSDT etc.), the most liquid perp tape.
"""
from __future__ import annotations

import argparse
import io
import os
import sys
import urllib.error
import urllib.request
import zipfile
from datetime import date, timedelta

import pandas as pd

BASE = "https://data.binance.vision/data/futures/um"
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
COLS = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume",
        "count", "taker_buy_volume", "taker_buy_quote_volume", "ignore"]


def _fetch_zip(url: str) -> pd.DataFrame | None:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "fsvo-lab"}), timeout=120) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        with z.open(z.namelist()[0]) as f:
            df = pd.read_csv(f, header=None, names=COLS)
    if not str(df.iloc[0, 0]).isdigit():  # newer files ship a header row
        df = df.iloc[1:]
    return df


def _months_back(n: int, today: date) -> list[str]:
    out, y, m = [], today.year, today.month
    for _ in range(n):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        out.append(f"{y:04d}-{m:02d}")
    return sorted(out)


def download(coin: str, months: int = 12, today: date | None = None) -> pd.DataFrame:
    today = today or date.today()
    sym = f"{coin}USDT"
    parts = []
    for ym in _months_back(months, today):
        df = _fetch_zip(f"{BASE}/monthly/klines/{sym}/1m/{sym}-1m-{ym}.zip")
        print(f"  {sym} {ym}: {'missing' if df is None else len(df)}", file=sys.stderr)
        if df is not None:
            parts.append(df)
    d = today.replace(day=1)
    while d < today:
        df = _fetch_zip(f"{BASE}/daily/klines/{sym}/1m/{sym}-1m-{d.isoformat()}.zip")
        if df is not None:
            parts.append(df)
        d += timedelta(days=1)
    df = pd.concat(parts, ignore_index=True)
    df["open_time"] = pd.to_numeric(df["open_time"])
    for c in ("open", "high", "low", "close", "volume"):
        df[c] = pd.to_numeric(df[c])
    df = df.drop_duplicates("open_time").sort_values("open_time")
    df.index = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    return df[["open", "high", "low", "close", "volume"]]


def load(coin: str) -> pd.DataFrame:
    return pd.read_pickle(os.path.join(ROOT, f"{coin}_1m.pkl"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("coins", nargs="+")
    ap.add_argument("--months", type=int, default=12)
    a = ap.parse_args()
    os.makedirs(ROOT, exist_ok=True)
    for coin in a.coins:
        df = download(coin.upper(), a.months)
        df.to_pickle(os.path.join(ROOT, f"{coin.upper()}_1m.pkl"))
        print(f"{coin}: {len(df)} bars {df.index[0]} -> {df.index[-1]}")


if __name__ == "__main__":
    main()
