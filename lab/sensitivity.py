"""Rerun the 15m/1h/4h cascade with every FSVZO setting that fits the 1H chart (see fit_chart.py)."""
import sys; import os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from lab import engine, run
from lab.fsvzo import FsvzoParams, fsvzo, DOT
from lab.data import load
coins = ["BTC", "ETH", "SOL"]
SETS = {"perpbot default (32,4,14,3)": FsvzoParams(),
        "fit A (32,8,10,1)": FsvzoParams(length=10, fourier_window=32, harmonics=8, smooth=1),
        "fit B (32,8,7,1)": FsvzoParams(length=7, fourier_window=32, harmonics=8, smooth=1),
        "fit C (24,5,7,5)": FsvzoParams(length=7, fourier_window=24, harmonics=5, smooth=5),
        "fit D (16,2,10,1)": FsvzoParams(length=10, fourier_window=16, harmonics=2, smooth=1)}
def ind(bars, p):
    i = fsvzo(bars, p)
    i["dot"] = i["state"].map(DOT).map(engine.COLOR).fillna(0).astype(int)
    i["line"] = np.where(i["fsvzo"].isna(), 0, np.where(i["rising"], 1, -1)).astype(int)
    return i
raw = {c: load(c) for c in coins}
bars = {c: {tf: engine.resample(raw[c], tf) for tf in ("15m", "1h", "4h")} for c in coins}
print("15m/1h/4h cascade, exit on opposite dot. OOS return avg/coin (coins up) | trades")
for entry_mode in ("15m default", "15m same as HTF"):
    for name, p in SETS.items():
        line = []
        for side, mh, col in (("both", 1, "line"), ("long", 1, "line"), ("long", 5, "line"), ("long", 5, "dot")):
            rs, ups, n = [], 0, 0
            for c in coins:
                pe = FsvzoParams() if entry_mode == "15m default" else p
                d = {"bars": bars[c], "ind": {"15m": ind(bars[c]["15m"], pe), "1h": ind(bars[c]["1h"], p), "4h": ind(bars[c]["4h"], p)}}
                ctx = run.context(d, ("15m", "1h", "4h"), col)
                tr = run.run_one(ctx, "cascade", "flip", side, min_hold=mh)
                _, s, _, _ = run.split_stats(ctx, tr, 15)
                rs.append(s.get("ret1x", 0)); ups += s.get("ret1x", 0) > 0; n += s.get("n", 0)
            line.append(f"{side}/hold{mh}/{col}: {np.mean(rs)*100:+6.1f}% ({ups}/3) n={n}")
        print(f"[{entry_mode}] {name:28s} | " + " | ".join(line))
