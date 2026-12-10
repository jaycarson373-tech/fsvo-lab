"""Rules from the Dec 9 Bybit 5m chart, tested on 12 months of BTC/ETH/SOL.

R1  15m red  -> short every 5m red dot, take profit at the next 5m green dot (mirror for longs).
R2  1m + 3m + 5m + 15m all turn the same colour (the last one just flipped) -> trade that way.
R3  R2, but only at an extreme: 15m FSVZO below -40 for longs / above +40 for shorts ("calls the bottom").
Everything is simulated on 1m candles using only CLOSED higher-timeframe candles.

    python3 -m lab.confluence BTC ETH SOL
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from .data import load
from .engine import align, indicator, resample, simulate, stats

TFS = ("1m", "3m", "5m", "15m")


def frame(coin: str):
    df = load(coin)
    base = df.copy()
    cols = {}
    for tf in TFS:
        ind = indicator(resample(df, tf))
        a = ind[["fsvzo", "line"]] if tf == "1m" else align(base, "1m", ind, tf)[["fsvzo", "line"]]
        cols[f"c{tf}"] = a["line"].fillna(0).to_numpy().astype(int)
        cols[f"o{tf}"] = a["fsvzo"].fillna(0).to_numpy()
    return base, cols


def rules(c, rule, side, exit_tf, extreme=40.0):
    c5, c15 = c["c5m"], c["c15m"]
    p5 = np.roll(c5, 1); p5[0] = 0
    dot5_red, dot5_green = (c5 == -1) & (p5 != -1), (c5 == 1) & (p5 != 1)
    allg = (c["c1m"] == 1) & (c["c3m"] == 1) & (c5 == 1) & (c15 == 1)
    allr = (c["c1m"] == -1) & (c["c3m"] == -1) & (c5 == -1) & (c15 == -1)
    pg, pr = np.roll(allg, 1), np.roll(allr, 1)
    pg[0] = pr[0] = False
    if rule == "R1":
        le, se = dot5_green & (c15 == 1), dot5_red & (c15 == -1)
    elif rule == "R2":
        le, se = allg & ~pg, allr & ~pr
    elif rule == "R3":
        le, se = allg & ~pg & (c["o15m"] < -extreme), allr & ~pr & (c["o15m"] > extreme)
    if side == "long":
        se = np.zeros_like(se)
    elif side == "short":
        le = np.zeros_like(le)
    ce = c[f"c{exit_tf}"]
    return le, se, ce == -1, ce == 1


def main():
    coins = [x.upper() for x in (sys.argv[1:] or ["BTC", "ETH", "SOL"])]
    data = {coin: frame(coin) for coin in coins}
    print("OOS = after the 2/3 cut (never used to pick). Returns compound full equity at 1x after fees.")
    print(f"{'rule':4s} {'side':5s} {'exit on':12s} {'min hold':>8s} | {'IS ret':>8s} | {'OOS ret':>8s} {'up':>4s} {'trades':>7s} {'/day':>5s} {'win':>4s} {'avg':>8s}")
    for rule in ("R1", "R2", "R3"):
        for side in ("both", "long", "short"):
            for exit_tf in ("5m", "15m") if rule == "R1" else ("3m", "5m", "15m"):
                for mh in (1, 15):
                    r_is, r_oos, ups, n, wins, avgs, perday = [], [], 0, 0, [], [], []
                    for coin in coins:
                        b, c = data[coin]
                        le, se, lx, sx = rules(c, rule, side, exit_tf)
                        tr = simulate(b["open"].tolist(), b["high"].tolist(), b["low"].tolist(), b["close"].tolist(),
                                      le.tolist(), se.tolist(), lx.tolist(), sx.tolist(), min_hold=mh)
                        cut = int(len(b) * 2 / 3)
                        d_is = (b.index[cut] - b.index[0]).total_seconds() / 86400
                        d_oos = (b.index[-1] - b.index[cut]).total_seconds() / 86400
                        s_is = stats([t for t in tr if t.i_in < cut], d_is, 1)
                        s_o = stats([t for t in tr if t.i_in >= cut], d_oos, 1)
                        r_is.append(s_is.get("ret1x", 0)); r_oos.append(s_o.get("ret1x", 0))
                        ups += s_o.get("ret1x", 0) > 0; n += s_o.get("n", 0)
                        wins.append(s_o.get("win", 0)); avgs.append(s_o.get("avg", 0)); perday.append(s_o.get("per_day", 0))
                    print(f"{rule:4s} {side:5s} {exit_tf + ' dot':12s} {mh:8d} | {np.mean(r_is)*100:+7.1f}% | {np.mean(r_oos)*100:+7.1f}% {ups}/{len(coins)} {n:7d} {np.mean(perday):5.1f} {np.mean(wins)*100:3.0f}% {np.mean(avgs)*100:+7.3f}%")


if __name__ == "__main__":
    main()
