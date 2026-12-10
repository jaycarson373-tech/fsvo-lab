"""30m checks from the Dec 9 Bybit 30m chart, plus a gross-edge (no fees) view.

R4  trade every 30m dot: green dot -> long, red dot -> short (always in, "short, long, short").
R5  30m red -> short every 5m red dot, take profit at the 5m green dot (mirror for longs).
R1  15m red -> short every 5m red dot, take profit at the 5m green dot (from lab.confluence).
R3  1m+3m+5m+15m all flip one way while 15m FSVZO is past +/-40 (from lab.confluence).

    python3 -m lab.tf30 BTC ETH SOL                     # with fees
    LAB_FEE=0 LAB_SLIP=0 python3 -m lab.tf30 BTC ETH SOL  # gross: is there any edge before costs?
"""
from __future__ import annotations

import sys

import numpy as np

from . import engine
from .confluence import rules
from .data import load
from .engine import align, indicator, resample, simulate, stats


def frame(coin):
    df = load(coin)
    cols = {}
    for tf in ("1m", "3m", "5m", "15m", "30m"):
        ind = indicator(resample(df, tf))
        a = ind[["fsvzo", "line"]] if tf == "1m" else align(df, "1m", ind, tf)[["fsvzo", "line"]]
        cols[f"c{tf}"] = a["line"].fillna(0).to_numpy().astype(int)
        cols[f"o{tf}"] = a["fsvzo"].fillna(0).to_numpy()
    return df, cols


def sig(c, rule):
    if rule in ("R1", "R3"):
        return rules(c, rule, "both", "15m" if rule == "R3" else "5m")
    c30, c5 = c["c30m"], c["c5m"]
    p30 = np.roll(c30, 1); p30[0] = 0
    p5 = np.roll(c5, 1); p5[0] = 0
    if rule == "R4":
        return (c30 == 1) & (p30 != 1), (c30 == -1) & (p30 != -1), c30 == -1, c30 == 1
    if rule == "R5":
        return (c5 == 1) & (p5 != 1) & (c30 == 1), (c5 == -1) & (p5 != -1) & (c30 == -1), c5 == -1, c5 == 1


def main():
    coins = [x.upper() for x in (sys.argv[1:] or ["BTC", "ETH", "SOL"])]
    data = {coin: frame(coin) for coin in coins}
    print(f"costs per side: fee {engine.FEE*100:.3f}% + slippage {engine.SLIP*100:.3f}%")
    print(f"{'rule':4s} | {'OOS ret':>8s} {'up':>4s} {'trades':>7s} {'/day':>5s} {'win':>4s} {'avg/trade':>10s} | {'IS ret':>8s}")
    for rule in ("R4", "R5", "R1", "R3"):
        ro, ri, ups, n, w, a, pdy = [], [], 0, 0, [], [], []
        for coin in coins:
            b, c = data[coin]
            le, se, lx, sx = sig(c, rule)
            tr = simulate(b["open"].tolist(), b["high"].tolist(), b["low"].tolist(), b["close"].tolist(),
                          le.tolist(), se.tolist(), lx.tolist(), sx.tolist())
            cut = int(len(b) * 2 / 3)
            d_is = (b.index[cut] - b.index[0]).total_seconds() / 86400
            d_oos = (b.index[-1] - b.index[cut]).total_seconds() / 86400
            si = stats([t for t in tr if t.i_in < cut], d_is, 1)
            so = stats([t for t in tr if t.i_in >= cut], d_oos, 1)
            ri.append(si.get("ret1x", 0)); ro.append(so.get("ret1x", 0)); ups += so.get("ret1x", 0) > 0
            n += so.get("n", 0); w.append(so.get("win", 0)); a.append(so.get("avg", 0)); pdy.append(so.get("per_day", 0))
        print(f"{rule:4s} | {np.mean(ro)*100:+7.1f}% {ups}/{len(coins)} {n:7d} {np.mean(pdy):5.1f} {np.mean(w)*100:3.0f}% {np.mean(a)*100:+9.4f}% | {np.mean(ri)*100:+7.1f}%")


if __name__ == "__main__":
    main()
