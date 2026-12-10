"""Paper market maker on REAL mainnet's public trade tape.

Question: if we quote maker-only (0% maker fee on REAL beta) a little inside the current price,
how much volume would the tape have filled, and would we make or lose money doing it?

Fill model (conservative): our bid fills only when a trade prints STRICTLY BELOW our bid
(someone sold through our price - we'd have been hit first at our better price), and only for
min(our size, that trade's notional). Same for asks above. Equal-price prints don't fill us
(we'd be behind the queue). Quotes are re-centred on the last trade price after every print.
Inventory is capped; when at the cap we only quote the side that reduces it. PnL marks the
inventory at the last price. No funding.

    python3 -m lab.mm_sim data/real_mainnet_trades.json
"""
from __future__ import annotations

import itertools
import json
import sys
from collections import defaultdict

import numpy as np


def load(path):
    rows = json.load(open(path))
    rows.sort(key=lambda r: (int(r["created_at_ms"]), int(r["id"])))
    by = defaultdict(list)
    for r in rows:
        by[r["market_id"]].append((int(r["created_at_ms"]), float(r["price"]), float(r["volume"])))
    return by


def run(trades, half_bps, size_usd, cap_usd, skew):
    inv = 0.0          # units of the asset (+long)
    cash = 0.0
    vol = 0.0
    fills = 0
    last = trades[0][1]
    peak = trough = 0.0
    for _, p, q in trades[1:]:
        inv_usd = inv * last
        k = skew * (inv_usd / cap_usd) if cap_usd else 0.0          # lean quotes against inventory
        bid = last * (1 - (half_bps + max(k, 0) * half_bps) / 1e4)
        ask = last * (1 + (half_bps + max(-k, 0) * half_bps) / 1e4)
        notional = p * q
        if p < bid and inv_usd < cap_usd:                            # someone sold through our bid
            take = min(size_usd, notional, cap_usd - inv_usd) / bid
            inv += take; cash -= take * bid; vol += take * bid; fills += 1
        elif p > ask and inv_usd > -cap_usd:                         # someone bought through our ask
            take = min(size_usd, notional, cap_usd + inv_usd) / ask
            inv -= take; cash += take * ask; vol += take * ask; fills += 1
        last = p
        pnl = cash + inv * last
        peak = max(peak, pnl); trough = min(trough, pnl - peak)
    return {"pnl": cash + inv * last, "vol": vol, "fills": fills, "dd": trough, "inv_end": inv * last}


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "data/real_mainnet_trades.json"
    by = load(path)
    t0 = min(t[0][0] for t in by.values()); t1 = max(t[-1][0] for t in by.values())
    days = (t1 - t0) / 86400000
    print(f"tape: {sum(len(v) for v in by.values())} trades, {len(by)} markets, {days*24:.1f} hours")
    print(f"{'half-spread':>11} {'size':>6} {'inv cap':>8} {'skew':>5} | {'volume/day':>12} {'pnl/day':>10} {'$ per $1M vol':>14} {'worst dd':>9} {'fills':>6}")
    res = []
    for h, s, cap, sk in itertools.product((1, 2, 3, 5, 10, 20), (10, 50), (200, 1000), (0.0, 1.0)):
        tot = {"pnl": 0.0, "vol": 0.0, "fills": 0, "dd": 0.0}
        for trades in by.values():
            if len(trades) < 50:
                continue
            r = run(trades, h, s, cap, sk)
            for k in tot:
                tot[k] += r[k]
        per_m = tot["pnl"] / tot["vol"] * 1e6 if tot["vol"] else 0.0
        res.append((h, s, cap, sk, tot["vol"] / days, tot["pnl"] / days, per_m, tot["dd"], tot["fills"]))
    for h, s, cap, sk, v, p, pm, dd, n in res:
        print(f"{h:>9}bp ${s:>5} ${cap:>7} {sk:>5.1f} | ${v:>11,.0f} ${p:>9,.2f} ${pm:>13,.0f} ${dd:>8,.0f} {n:>6}")


if __name__ == "__main__":
    main()
