"""Run the FSVZO strategy grid and write results/lab_report.md.

    python3 -m lab.run BTC ETH SOL

Each strategy = entry timeframe + up to two higher-timeframe filters + an entry rule + an exit
rule + a side. The first 2/3 of the data ranks strategies (in-sample, IS); the last 1/3 is the
out-of-sample (OOS) check that was never used to pick anything.
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from .data import load
from .engine import TF_MIN, align, equity, indicator, resample, simulate, stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STACKS = [("1m", "5m", "15m"), ("3m", "15m", "1h"), ("5m", "15m", "1h"),
          ("5m", "1h", "4h"), ("15m", "1h", "4h"), ("1h", "4h", None)]

FAMILIES = {
    # name: (description, exits, sides)
    "flip": ("dot flip, no filter", ["flip"], ["both"]),
    "htf1": ("dot flip + 1st higher TF agrees", ["flip", "htf"], ["both"]),
    "cascade": ("dot flip + both higher TFs agree", ["flip", "htf", "flip_sl", "sltp"], ["both", "long", "short"]),
    "cascade_confirm": ("cascade, enter after 2 bars of the new colour", ["flip", "htf"], ["both"]),
    "cascade_strong": ("cascade, only strong state + 1st HTF beyond ±15", ["flip", "htf"], ["both"]),
    "pullback": ("1st HTF agrees + entry TF came from the opposite 40 zone", ["flip", "flip_sl"], ["both"]),
    "fade": ("dot at an extreme (±60) on the entry TF, trade the reversal", ["flip", "flip_sl"], ["both"]),
    "fade_htf": ("fade, and the 1st HTF is past ±40 too", ["flip"], ["both"]),
}
EXIT_DESC = {"flip": "opposite dot", "htf": "1st HTF stops agreeing",
             "flip_sl": "opposite dot, 1% stop / 3% take", "sltp": "1% stop / 2% take only"}


def build(coin: str) -> dict:
    df = load(coin)
    tfs = sorted({tf for s in STACKS for tf in s if tf}, key=lambda x: TF_MIN[x])
    bars = {tf: resample(df, tf) for tf in tfs}
    ind = {tf: indicator(bars[tf]) for tf in tfs}
    return {"bars": bars, "ind": ind}


COLOR_COL = "line"


def context(d: dict, stack, color_col: str | None = None) -> dict:
    col = color_col or COLOR_COL
    e, f1, f2 = stack
    b, ie = d["bars"][e], d["ind"][e]
    ctx = {"t": b.index, "o": b["open"].to_numpy(), "h": b["high"].to_numpy(), "l": b["low"].to_numpy(),
           "c": b["close"].to_numpy(), "ce": ie[col].to_numpy(), "oe": ie["fsvzo"].fillna(0).to_numpy(),
           "ne": ie["noise_ratio"].abs().to_numpy(), "st": ie["state"].to_numpy()}
    a1 = align(b, e, d["ind"][f1], f1)
    ctx["h1c"], ctx["h1o"] = a1[col].fillna(0).to_numpy(), a1["fsvzo"].fillna(0).to_numpy()
    if f2:
        a2 = align(b, e, d["ind"][f2], f2)
        ctx["h2c"], ctx["h2o"] = a2[col].fillna(0).to_numpy(), a2["fsvzo"].fillna(0).to_numpy()
    else:
        ctx["h2c"], ctx["h2o"] = np.ones(len(b), int), np.zeros(len(b))
    return ctx


def signals(ctx, fam, exit_rule, side, extra=None):
    ce, oe = ctx["ce"], ctx["oe"]
    p1 = np.roll(ce, 1); p1[0] = 0
    p2 = np.roll(ce, 2); p2[:2] = 0
    fg, fr = (ce == 1) & (p1 != 1), (ce == -1) & (p1 != -1)
    up1, dn1 = ctx["h1c"] == 1, ctx["h1c"] == -1
    up2, dn2 = ctx["h2c"] == 1, ctx["h2c"] == -1
    po = np.roll(oe, 1); po[0] = 0
    if fam == "flip":
        le, se = fg, fr
    elif fam == "htf1":
        le, se = fg & up1, fr & dn1
    elif fam == "cascade":
        le, se = fg & up1 & up2, fr & dn1 & dn2
    elif fam == "cascade_confirm":
        le = (ce == 1) & (p1 == 1) & (p2 != 1) & up1 & up2
        se = (ce == -1) & (p1 == -1) & (p2 != -1) & dn1 & dn2
    elif fam == "cascade_strong":
        st = ctx["st"]
        le = fg & up1 & up2 & (st == "strong_bull") & (ctx["h1o"] > 15)
        se = fr & dn1 & dn2 & (st == "strong_bear") & (ctx["h1o"] < -15)
    elif fam == "pullback":
        mn = pd.Series(oe).rolling(6, min_periods=1).min().to_numpy()
        mx = pd.Series(oe).rolling(6, min_periods=1).max().to_numpy()
        le, se = fg & up1 & (mn < -40), fr & dn1 & (mx > 40)
    elif fam == "fade":
        le, se = fg & (po <= -60), fr & (po >= 60)
    elif fam == "fade_htf":
        le, se = fg & (po <= -60) & (ctx["h1o"] < -40), fr & (po >= 60) & (ctx["h1o"] > 40)
    else:
        raise ValueError(fam)
    if extra is not None:  # extra entry filter (used by the false-entry study)
        le, se = le & extra(ctx, 1), se & extra(ctx, -1)
    if side == "long":
        se = np.zeros_like(se)
    elif side == "short":
        le = np.zeros_like(le)
    stop = take = None
    if exit_rule == "htf":
        lx, sx = ctx["h1c"] != 1, ctx["h1c"] != -1
    elif exit_rule == "sltp":
        lx, sx = np.zeros_like(le), np.zeros_like(se)
        stop, take = 0.01, 0.02
    else:
        lx, sx = ce == -1, ce == 1
        if exit_rule == "flip_sl":
            stop, take = 0.01, 0.03
    return le, se, lx, sx, stop, take


def run_one(ctx, fam, exit_rule, side, extra=None, min_hold=1):
    le, se, lx, sx, stop, take = signals(ctx, fam, exit_rule, side, extra)
    return simulate(ctx["o"].tolist(), ctx["h"].tolist(), ctx["l"].tolist(), ctx["c"].tolist(),
                    le.tolist(), se.tolist(), lx.tolist(), sx.tolist(), stop, take, min_hold=min_hold)


def split_stats(ctx, trades, bar_min):
    t = ctx["t"]
    cut_i = int(len(t) * 2 / 3)
    days_is = (t[cut_i] - t[0]).total_seconds() / 86400
    days_oos = (t[-1] - t[cut_i]).total_seconds() / 86400
    tis = [x for x in trades if x.i_in < cut_i]
    toos = [x for x in trades if x.i_in >= cut_i]
    return stats(tis, days_is, bar_min), stats(toos, days_oos, bar_min), toos, str(t[cut_i])[:10]


def main():
    coins = [c.upper() for c in (sys.argv[1:] or ["BTC", "ETH", "SOL"])]
    t0 = time.time()
    rows = []
    oos_trades = {}
    data = {}
    for coin in coins:
        data[coin] = build(coin)
        print(f"{coin}: indicators built ({time.time()-t0:.0f}s)", file=sys.stderr)
        for stack in STACKS:
            ctx = context(data[coin], stack)
            bm = TF_MIN[stack[0]]
            for fam, (_, exits, sides) in FAMILIES.items():
                if stack[2] is None and fam.startswith("cascade"):
                    continue
                for ex in exits:
                    for side in sides:
                        tr = run_one(ctx, fam, ex, side)
                        s_is, s_oos, toos, cut = split_stats(ctx, tr, bm)
                        key = ("/".join(x for x in stack if x), fam, ex, side)
                        oos_trades[(coin,) + key] = toos
                        rows.append({"coin": coin, "stack": key[0], "family": fam, "exit": ex, "side": side,
                                     "cut": cut, **{f"is_{k}": v for k, v in s_is.items()},
                                     **{f"oos_{k}": v for k, v in s_oos.items()}})
            print(f"  {coin} {stack}: done ({time.time()-t0:.0f}s)", file=sys.stderr)
    df = pd.DataFrame(rows)
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    df.to_csv(os.path.join(ROOT, "results", "lab_all.csv"), index=False)
    study = false_entry_study(data, coins)
    lev = leverage_table(df, oos_trades)
    sanity = sanity_values(data, coins[0])
    dots = dot_compare(data, coins)
    hold = min_hold_study(data, coins)
    write_report(df, study, lev, sanity, coins, data, dots, hold)
    print(f"done in {time.time()-t0:.0f}s", file=sys.stderr)


def agg(df):
    g = df.groupby(["stack", "family", "exit", "side"])
    out = g.agg(is_ret=("is_ret1x", "mean"), is_pf=("is_pf", "mean"), is_n=("is_n", "sum"),
                oos_ret=("oos_ret1x", "mean"), oos_pf=("oos_pf", "mean"), oos_n=("oos_n", "sum"),
                oos_win=("oos_win", "mean"), oos_avg=("oos_avg", "mean"), oos_mdd=("oos_mdd1x", "max"),
                oos_per_day=("oos_per_day", "mean"), false_pct=("oos_false_pct", "mean"),
                false_loss=("oos_false_loss_share", "mean"), hold_h=("oos_hold_h", "mean"),
                coins_up=("oos_ret1x", lambda s: int((s > 0).sum()))).reset_index()
    return out


LEVS = (1, 3, 5, 10)


def leverage_table(df, oos_trades):
    a = agg(df)
    top = a[a["is_n"] >= 60].sort_values("is_ret", ascending=False).head(8)
    rows = []
    for _, r in top.iterrows():
        res = {}
        for lev in LEVS:
            vals, blown = [], 0
            for coin in df["coin"].unique():
                tr = oos_trades.get((coin, r["stack"], r["family"], r["exit"], r["side"]), [])
                e = equity(tr, lev)
                vals.append(e["ret"]); blown += e["blown"]
            res[lev] = (float(np.mean(vals)), blown)
        rows.append((r, res))
    return rows


FILTERS = {
    "none (baseline)": None,
    "entry |noise| >= 0.5": lambda c, s: c["ne"] >= 0.5,
    "entry FSVZO beyond ±15 in the trade direction": lambda c, s: (c["oe"] * s) > 15,
    "entry FSVZO NOT already past ±40 (not late)": lambda c, s: (c["oe"] * s) < 40,
    "1h FSVZO beyond ±15 in the trade direction": lambda c, s: (c["h1o"] * s) > 15,
    "4h FSVZO beyond ±15 in the trade direction": lambda c, s: (c["h2o"] * s) > 15,
    "1h NOT stretched (1h FSVZO < 40 in the trade direction)": lambda c, s: (c["h1o"] * s) < 40,
}


def false_entry_study(data, coins):
    """Your cascade: 4h green + 1h green, long on the 15m green dot (mirror for shorts)."""
    stack = ("15m", "1h", "4h")
    out = {"filters": [], "buckets": {}, "speed": None}
    feats = []
    for coin in coins:
        ctx = context(data[coin], stack)
        tr = run_one(ctx, "cascade", "flip", "both")
        for t in tr:
            i = t.i_in - 1
            feats.append({"coin": coin, "net": t.net, "bars": t.bars, "side": t.side, "mae": t.mae, "mfe": t.mfe,
                          "false": t.net < 0 and t.bars <= 3 and t.reason == "signal",
                          "oe": ctx["oe"][i] * t.side, "ne": ctx["ne"][i], "h1o": ctx["h1o"][i] * t.side,
                          "h2o": ctx["h2o"][i] * t.side, "hour": ctx["t"][i].hour})
    f = pd.DataFrame(feats)
    out["n"] = len(f)
    out["false_rate"] = float(f["false"].mean())
    out["false_loss_share"] = float(-f.loc[f["false"], "net"].sum() / -f.loc[f["net"] < 0, "net"].sum())
    out["by_bars"] = f.groupby(f["bars"].clip(upper=12))["net"].agg(["count", "mean", lambda s: (s > 0).mean()]).reset_index().values.tolist()
    bins = {"oe": [-200, 0, 15, 30, 40, 60, 200], "ne": [0, 0.25, 0.5, 0.75, 1.01],
            "h1o": [-200, 0, 15, 40, 60, 200], "h2o": [-200, 0, 15, 40, 60, 200]}
    for col, b in bins.items():
        g = f.groupby(pd.cut(f[col], b), observed=True)
        out["buckets"][col] = [(str(k), int(len(v)), float(v["net"].mean()), float((v["net"] > 0).mean()),
                                float(v["false"].mean())) for k, v in g]
    hours = f.groupby(f["hour"] // 4 * 4)
    out["buckets"]["hour"] = [(f"{int(k):02d}-{int(k)+4:02d} UTC", int(len(v)), float(v["net"].mean()),
                               float((v["net"] > 0).mean()), float(v["false"].mean())) for k, v in hours]
    for name, fn in FILTERS.items():
        res = []
        for coin in coins:
            ctx = context(data[coin], stack)
            tr = run_one(ctx, "cascade", "flip", "both", fn)
            s = stats(tr, (ctx["t"][-1] - ctx["t"][0]).total_seconds() / 86400, 15)
            _, s_oos, _, _ = split_stats(ctx, tr, 15)
            res.append((s, s_oos))
        out["filters"].append((name, res))
    return out


def dot_compare(data, coins):
    """The headline cascade again, but with perpbot's dot colours instead of the line colour."""
    out = []
    for ex in ("flip", "htf"):
        for side in ("both", "long", "short"):
            r = []
            for coin in coins:
                for col in ("line", "dot"):
                    ctx = context(data[coin], ("15m", "1h", "4h"), col)
                    tr = run_one(ctx, "cascade", ex, side)
                    _, s_oos, _, _ = split_stats(ctx, tr, 15)
                    r.append((col, s_oos))
            line = [x for c, x in r if c == "line"]
            dot = [x for c, x in r if c == "dot"]
            m = lambda xs, k: float(np.mean([x.get(k, 0) for x in xs]))
            out.append((ex, side, m(line, "ret1x"), sum(x.get("n", 0) for x in line),
                        m(dot, "ret1x"), sum(x.get("n", 0) for x in dot)))
    return out


def min_hold_study(data, coins):
    """15m/1h/4h cascade: ignore the opposite dot for the first N candles of each trade."""
    out = []
    for col in ("line", "dot"):
        for side in ("both", "long", "short"):
            for mh in (1, 3, 5, 8):
                per = []
                for coin in coins:
                    ctx = context(data[coin], ("15m", "1h", "4h"), col)
                    tr = run_one(ctx, "cascade", "flip", side, min_hold=mh)
                    s_is, s_oos, _, _ = split_stats(ctx, tr, 15)
                    per.append((s_is, s_oos))
                out.append((col, side, mh,
                            float(np.mean([a.get("ret1x", 0) for a, _ in per])),
                            float(np.mean([b.get("ret1x", 0) for _, b in per])),
                            int(sum(b.get("n", 0) for _, b in per)),
                            float(np.mean([b.get("win", 0) for _, b in per])),
                            int(sum(1 for _, b in per if b.get("ret1x", 0) > 0))))
    return out


def sanity_values(data, coin):
    ind = data[coin]["ind"]["1h"].tail(13).iloc[:-1]
    bars = data[coin]["bars"]["1h"].loc[ind.index]
    return [(str(t)[:16], float(bars.loc[t, "close"]), float(r["fsvzo"]), r["state"]) for t, r in ind.iterrows()]


FINDINGS = [
    "1. **Does the code match your chart?** On **3m, exactly**: with perpbot's default settings (32, 4, 14, 3) it hits the -49.4 label on your Dec 8 screenshot to the decimal, plus the 63.6 top and the dot times. On **1H, no**: your chart is faster (about -61 vs -18 on Dec 8 at 12:00 ET, 91.4 vs 81 on Dec 9). Several faster settings fit your 1H (see `results/calibration.md`). Your indicator probably adjusts its lengths by timeframe. **The verdict below holds under every setting that fits**: rerun with each one, the cascade still loses (-54% to -82% both sides).",
    "2. **Your cascade (4h green + 1h green → 15m flip) loses money after fees**: -62% OOS trading both sides, 0 of 3 coins up. 54% of entries are false (the 15m line flips back within 3 candles), and those cause 77% of all losses. Average hold is under an hour.",
    "3. **The problem is the 15m flip, not the filter.** Trades that last 1-3 candles win 2-14% of the time. Trades that last 5+ win 50-96%. Ignoring the opposite dot for the first 5-8 candles helps every time (-62% → -45%), but not enough to make it profitable.",
    "4. **1m, 3m and 5m entries get destroyed by fees.** 16-90 trades a day at 0.13% round trip each.",
    "5. **No strategy here made money consistently.** The 15 strategies that ranked best before Aug 6 all lost after it. Leverage only multiplies the losses: at 10x several got liquidated.",
    "6. **The only lead:** perpbot's dot colours (which grey out noisy bars) + longs only + hold at least 3-5 candles made +6.5-7% OOS on 2 of 3 coins. But the same setup lost about -29% before Aug 6, so that's not a proven edge. Paper/testnet only.",
    "7. **The filters that cut losses most:** only enter when |noise ratio| ≥ 0.5 (-62% → -11%), or when 4h FSVZO is past ±15 in the trade direction (→ -31%). Mostly because they cut the number of trades.",
    "8. **Context:** this was a bear year (BTC ~90k → ~47k, ETH ~3,000 → ~1,430, SOL ~134 → ~60). Results can look different in a bull market.",
]


def pct(x, d=1):
    return "–" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x*100:+.{d}f}%"


def write_report(df, study, lev, sanity, coins, data, dots, hold):
    a = agg(df)
    cut = df["cut"].iloc[0]
    first = min(data[c]["bars"]["1m"].index[0] for c in coins)
    last = max(data[c]["bars"]["1m"].index[-1] for c in coins)
    L = []
    L.append("# FSVZO strategy lab")
    L.append("")
    L.append(f"Run {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · coins {', '.join(coins)} (Binance USD-M perps, 1m tape) · "
             f"{str(first)[:10]} → {str(last)[:10]}")
    L.append("")
    L.append("- **Indicator:** `lab/fsvzo.py`, copied unchanged from perpbot (which carried it over unchanged from the FSVO repo). Green dot = strong_bull / bull / oversold, red dot = strong_bear / bear / overbought, grey = noise-gated.")
    L.append("- **No look-ahead:** higher-timeframe colours are taken only from candles that had already closed. Signals at a candle close, filled at the next open.")
    L.append("- **Costs:** 0.045% taker fee + 0.02% slippage per side. Funding not included. Returns compound full equity at 1x unless stated.")
    L.append(f"- **IS / OOS:** strategies are ranked on data before **{cut}** (in-sample). The **OOS** columns are the data after that, never used for ranking. **OOS is the column that matters.**")
    L.append(f"- **False entry:** a losing trade closed by the opposite dot within 3 entry candles (a whipsaw).")
    L.append("")
    L.append("## Findings in plain words")
    L.append("")
    L.extend(FINDINGS)
    L.append("")
    L.append("## Your cascade: 4h green + 1h green → long on the 15m green dot (mirror for shorts)")
    L.append("")
    head = "| Exit | Side | OOS return (avg/coin) | Coins up | OOS trades | Win | Avg/trade | Profit factor | Max DD | False entries | Share of losses from false entries | Avg hold |"
    L.append(head)
    L.append("|" + "---|" * 12)
    sub = a[(a["stack"] == "15m/1h/4h") & (a["family"] == "cascade")]
    for _, r in sub.iterrows():
        L.append(f"| {EXIT_DESC[r['exit']]} | {r['side']} | {pct(r['oos_ret'])} | {r['coins_up']}/{len(coins)} | {int(r['oos_n'])} | "
                 f"{r['oos_win']*100:.0f}% | {pct(r['oos_avg'],3)} | {r['oos_pf']:.2f} | {pct(-r['oos_mdd'])} | {r['false_pct']*100:.0f}% | "
                 f"{r['false_loss']*100:.0f}% | {r['hold_h']:.1f}h |")
    L.append("")
    L.append("## The same cascade idea on every timeframe stack (exit = opposite dot, both sides)")
    L.append("")
    L.append("| Entry / 1st HTF / 2nd HTF | OOS return | Coins up | OOS trades | Trades/day | Win | Avg/trade | PF | Max DD | False entries |")
    L.append("|" + "---|" * 10)
    for _, r in a[(a["family"].isin(["cascade", "htf1"])) & (a["exit"] == "flip") & (a["side"] == "both")].sort_values("stack").iterrows():
        if r["family"] == "htf1" and r["stack"] != "1h/4h":
            continue
        L.append(f"| {r['stack']} | {pct(r['oos_ret'])} | {r['coins_up']}/{len(coins)} | {int(r['oos_n'])} | {r['oos_per_day']:.1f} | "
                 f"{r['oos_win']*100:.0f}% | {pct(r['oos_avg'],3)} | {r['oos_pf']:.2f} | {pct(-r['oos_mdd'])} | {r['false_pct']*100:.0f}% |")
    L.append("")
    L.append("## Top 15 strategies (ranked on IS, judged on OOS)")
    L.append("")
    L.append("| # | Stack | Rule | Exit | Side | IS return | **OOS return** | Coins up | OOS trades | Win | PF | Max DD | False entries |")
    L.append("|" + "---|" * 13)
    top = a[a["is_n"] >= 60].sort_values("is_ret", ascending=False).head(15)
    for k, (_, r) in enumerate(top.iterrows(), 1):
        L.append(f"| {k} | {r['stack']} | {FAMILIES[r['family']][0]} | {EXIT_DESC[r['exit']]} | {r['side']} | {pct(r['is_ret'])} | "
                 f"**{pct(r['oos_ret'])}** | {r['coins_up']}/{len(coins)} | {int(r['oos_n'])} | {r['oos_win']*100:.0f}% | {r['oos_pf']:.2f} | "
                 f"{pct(-r['oos_mdd'])} | {r['false_pct']*100:.0f}% |")
    L.append("")
    L.append("## Best by OOS (hindsight view — for spotting patterns, not for picking)")
    L.append("")
    L.append("| Stack | Rule | Exit | Side | IS return | OOS return | Coins up | OOS trades | PF |")
    L.append("|" + "---|" * 9)
    for _, r in a[a["oos_n"] >= 30].sort_values("oos_ret", ascending=False).head(10).iterrows():
        L.append(f"| {r['stack']} | {FAMILIES[r['family']][0]} | {EXIT_DESC[r['exit']]} | {r['side']} | {pct(r['is_ret'])} | "
                 f"{pct(r['oos_ret'])} | {r['coins_up']}/{len(coins)} | {int(r['oos_n'])} | {r['oos_pf']:.2f} |")
    L.append("")
    L.append("## Leverage on the top 8 (OOS only, average per coin, full equity per trade)")
    L.append("")
    L.append("| Stack | Rule | Exit | Side | 1x | 3x | 5x | 10x |")
    L.append("|" + "---|" * 8)
    for r, res in lev:
        cells = [f"{pct(res[x][0])}{' 💀×' + str(res[x][1]) if res[x][1] else ''}" for x in LEVS]
        L.append(f"| {r['stack']} | {FAMILIES[r['family']][0]} | {EXIT_DESC[r['exit']]} | {r['side']} | " + " | ".join(cells) + " |")
    L.append("")
    L.append("💀×N = that many coins hit liquidation (adverse move ≥ 1/leverage − 0.5% before the exit).")
    L.append("")
    L.append("## False-entry study (your 15m / 1h / 4h cascade, full history)")
    L.append("")
    L.append(f"{study['n']} trades. **{study['false_rate']*100:.0f}% are false entries**, and they cause **{study['false_loss_share']*100:.0f}% of all losses**.")
    L.append("")
    L.append("### How long the trade lasted vs how it did")
    L.append("| 15m candles held | Trades | Avg net | Win rate |")
    L.append("|---|---|---|---|")
    for b, n, m, w in study["by_bars"]:
        L.append(f"| {int(b)}{'+' if b == 12 else ''} | {int(n)} | {pct(m,3)} | {w*100:.0f}% |")
    L.append("")
    names = {"oe": "15m FSVZO at entry (signed in trade direction)", "ne": "15m |noise ratio| at entry",
             "h1o": "1h FSVZO at entry (signed)", "h2o": "4h FSVZO at entry (signed)", "hour": "Time of day"}
    for col, rows in study["buckets"].items():
        L.append(f"### {names[col]}")
        L.append("| Bucket | Trades | Avg net | Win rate | False-entry rate |")
        L.append("|---|---|---|---|---|")
        for b, n, m, w, fr in rows:
            L.append(f"| {b} | {n} | {pct(m,3)} | {w*100:.0f}% | {fr*100:.0f}% |")
        L.append("")
    L.append("### Filters tested on the cascade (each added on its own)")
    L.append("| Filter | Trades (all) | Win | Avg/trade | Return all (avg/coin) | **OOS return** | False entries |")
    L.append("|---|---|---|---|---|---|---|")
    for name, res in study["filters"]:
        al = [r[0] for r in res]
        oo = [r[1] for r in res]
        if not al or any(x.get("n", 0) == 0 for x in al):
            L.append(f"| {name} | 0 | – | – | – | – | – |")
            continue
        L.append(f"| {name} | {sum(x['n'] for x in al)} | {np.mean([x['win'] for x in al])*100:.0f}% | "
                 f"{pct(np.mean([x['avg'] for x in al]),3)} | {pct(np.mean([x['ret1x'] for x in al]))} | "
                 f"**{pct(np.mean([x.get('ret1x', 0) for x in oo]))}** | {np.mean([x['false_pct'] for x in al])*100:.0f}% |")
    L.append("")
    L.append("## Colour definition check (15m / 1h / 4h cascade, OOS)")
    L.append("")
    L.append("Everything above uses the **line colour** (green while FSVZO rises, red while it falls), like the chart. "
             "perpbot's **dot colours** also count overbought as red and oversold as green.")
    L.append("")
    L.append("| Exit | Side | Line colour: OOS return | trades | Dot colour: OOS return | trades |")
    L.append("|---|---|---|---|---|---|")
    for ex, side, lr, ln, dr, dn in dots:
        L.append(f"| {EXIT_DESC[ex]} | {side} | {pct(lr)} | {ln} | {pct(dr)} | {dn} |")
    L.append("")
    L.append("## Fixing the whipsaws: minimum hold (15m / 1h / 4h cascade, exit on opposite dot)")
    L.append("")
    L.append("The opposite dot is ignored for the first N 15m candles of each trade.")
    L.append("")
    L.append("| Colours | Side | Min hold | IS return | **OOS return** | Coins up (OOS) | OOS trades | OOS win |")
    L.append("|---|---|---|---|---|---|---|---|")
    for col, side, mh, ri, ro, n, w, up in hold:
        L.append(f"| {col} | {side} | {mh} | {pct(ri)} | **{pct(ro)}** | {up}/{len(coins)} | {n} | {w*100:.0f}% |")
    L.append("")
    L.append(f"## Sanity check vs your TradingView chart ({coins[0]}USDT.P, 1h, last 12 closed candles)")
    L.append("")
    L.append("Open the Data Window on TradingView (BINANCE:BTCUSDT.P, 1h) and compare FSVZO on these candles. "
             "Small differences are expected if your chart uses another exchange's feed. Big ones mean the code and the chart disagree.")
    L.append("")
    L.append("| Candle open (UTC) | Close | FSVZO | State |")
    L.append("|---|---|---|---|")
    for t, c, v, s in sanity:
        L.append(f"| {t} | {c:,.1f} | {v:.1f} | {s} |")
    L.append("")
    with open(os.path.join(ROOT, "results", "lab_report.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
