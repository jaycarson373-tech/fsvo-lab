"""MM sim v2 on REAL mainnet's 3-day tape: per market, organic flow only, in-sample / out-of-sample.

Why v2: ~96% of REAL mainnet volume is the two designated market makers trading with each other. Those prints
would not fill our resting quotes in reality, so v1 (all prints) overstates fill volume. Here a print counts only if
at least one side is NOT a designated MM ("organic"). Designated MMs = accounts on both sides of most volume
(detected from the tape: top accounts by volume share, see the report header).

Fill model as v1 (conservative): our bid fills only on a print strictly below it, for min(size, print notional);
quotes re-centre on the last print; inventory capped; at the cap only the reducing side quotes; skew leans
quotes against inventory. Marked to last price. Maker fee 0 on REAL beta. No funding.

Split: first 2/3 of the window picks the best config per market (in-sample), last 1/3 scores it (out-of-sample).

    python3 -m lab.mm_sim2 data/real_mainnet_trades.json [--md results/mm_real_3d.md]
"""
from __future__ import annotations

import itertools
import json
import sys
import urllib.request
from collections import Counter, defaultdict

from lab.mm_sim import run

GRID = list(itertools.product((2, 3, 5, 10, 15, 20, 30), (10, 25, 50), (100, 300), (0.0, 1.0)))


def market_names() -> dict[str, str]:
    try:
        with urllib.request.urlopen("https://indexer.api.real.xyz/api/v1/markets", timeout=15) as r:
            return {m["id"]: m["symbol"] for m in json.load(r)["data"]}
    except Exception:  # noqa: BLE001 - names are cosmetic
        return {}


def main():
    path = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "data/real_mainnet_trades.json"
    md_out = sys.argv[sys.argv.index("--md") + 1] if "--md" in sys.argv else None
    rows = json.load(open(path))
    rows.sort(key=lambda r: (int(r["created_at_ms"]), int(r["id"])))
    names = market_names()

    acct_vol = Counter()
    total = 0.0
    for r in rows:
        n = float(r["price"]) * float(r["volume"])
        acct_vol[r["buyer_account_id"]] += n
        acct_vol[r["seller_account_id"]] += n
        total += n
    # designated MMs: the accounts that together sit on one side of >= 90% of notional (each counted per side)
    mms, cum = [], 0.0
    for a, v in acct_vol.most_common():
        if cum / (2 * total) >= 0.90 or len(mms) >= 4:
            break
        mms.append(a)
        cum += v
    mm = set(mms)

    t0, t1 = int(rows[0]["created_at_ms"]), int(rows[-1]["created_at_ms"])
    days = (t1 - t0) / 86_400_000
    split = t0 + (t1 - t0) * 2 / 3
    by_all, by_org = defaultdict(list), defaultdict(list)
    org_n = 0.0
    fee_trades = 0
    for r in rows:
        t, p, q = int(r["created_at_ms"]), float(r["price"]), float(r["volume"])
        by_all[r["market_id"]].append((t, p, q))
        if not (r["buyer_account_id"] in mm and r["seller_account_id"] in mm):
            by_org[r["market_id"]].append((t, p, q))
            org_n += p * q
        if float(r["buyer_fee_paid"] or 0) or float(r["seller_fee_paid"] or 0):
            fee_trades += 1

    out = []
    w = out.append
    w(f"# REAL mainnet MM sim v2: {len(rows):,} trades, {days*24:.1f} h, {len(by_all)} markets")
    w("")
    w(f"- Total notional ${total/days:,.0f}/day; organic (not MM-vs-MM) ${org_n/days:,.0f}/day ({org_n/total*100:.1f}%).")
    w(f"- Designated MM accounts detected: {', '.join(a[:10] + '…' for a in mms)} "
      f"({sum(acct_vol[a] for a in mms)/(2*total)*100:.1f}% of one-side notional).")
    w(f"- Trades with any fee paid: {fee_trades/len(rows)*100:.2f}%.")
    w(f"- Unique accounts: {len(acct_vol)}.")
    w("")
    w("## Per market, organic flow: best config in-sample (first 2/3), scored out-of-sample (last 1/3)")
    w("")
    w("| market | organic $/day | best half-spread bps | size $ | cap $ | skew | IS pnl/day | OOS pnl/day | OOS vol/day | OOS $ per $1M | OOS worst dd |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    totals = {"pnl": 0.0, "vol": 0.0}
    for mid, trades in sorted(by_org.items(), key=lambda kv: -sum(p * q for _, p, q in kv[1])):
        if len(trades) < 100:
            continue
        ins = [x for x in trades if x[0] < split]
        oos = [x for x in trades if x[0] >= split]
        if len(ins) < 50 or len(oos) < 30:
            continue
        isd, oosd = (split - t0) / 86_400_000, (t1 - split) / 86_400_000
        best = None
        for h, s, cap, sk in GRID:
            r = run(ins, h, s, cap, sk)
            # rank by pnl, tiebreak volume; require it to actually trade
            key = (r["pnl"], r["vol"]) if r["fills"] >= 5 else (-1e9, 0)
            if best is None or key > best[0]:
                best = (key, (h, s, cap, sk), r)
        (h, s, cap, sk), ris = best[1], best[2]
        ro = run(oos, h, s, cap, sk)
        totals["pnl"] += ro["pnl"]
        totals["vol"] += ro["vol"]
        org_day = sum(p * q for _, p, q in trades) / days
        per_m = ro["pnl"] / ro["vol"] * 1e6 if ro["vol"] else 0.0
        w(f"| {names.get(mid, mid[:10])} | ${org_day:,.0f} | {h} | {s} | {cap} | {sk:.0f} | ${ris['pnl']/isd:,.2f} | "
          f"${ro['pnl']/oosd:,.2f} | ${ro['vol']/oosd:,.0f} | ${per_m:,.0f} | ${ro['dd']:,.2f} |")
    oosd = (t1 - split) / 86_400_000
    w("")
    w(f"**All markets, out-of-sample:** pnl ${totals['pnl']/oosd:,.2f}/day on ${totals['vol']/oosd:,.0f}/day volume "
      f"(${(totals['pnl']/totals['vol']*1e6) if totals['vol'] else 0:,.0f} per $1M).")
    w("")
    w("## Same grid, all markets pooled, all prints vs organic only (whole window)")
    w("")
    w("| flow | half-spread bps | size $ | cap $ | skew | vol/day | pnl/day | $ per $1M |")
    w("|---|---|---|---|---|---|---|---|")
    for label, book in (("all prints", by_all), ("organic", by_org)):
        for h, s, cap, sk in [(g) for g in GRID if g[1] == 25 and g[2] == 300 and g[3] == 1.0]:
            pnl = vol = 0.0
            for trades in book.values():
                if len(trades) < 50:
                    continue
                r = run(trades, h, s, cap, sk)
                pnl += r["pnl"]; vol += r["vol"]
            w(f"| {label} | {h} | {s} | {cap} | {sk:.0f} | ${vol/days:,.0f} | ${pnl/days:,.2f} | ${(pnl/vol*1e6) if vol else 0:,.0f} |")
    md = "\n".join(out)
    print(md)
    if md_out:
        open(md_out, "w").write(md + "\n")


if __name__ == "__main__":
    main()
