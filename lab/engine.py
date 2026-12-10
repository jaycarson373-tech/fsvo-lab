"""Backtest engine for FSVZO strategies on multiple timeframes.

- Indicator: lab/fsvzo.py (copied unchanged from perpbot, which carried it over unchanged from
  the FSVO repo). Dot colour = perpbot's DOT map: green = strong_bull/bull/oversold,
  red = strong_bear/bear/overbought, grey = noise-gated.
- No look-ahead: a higher-timeframe value is used only once that higher-timeframe candle has
  CLOSED. Signals are read at an entry-timeframe candle close and filled at the next open.
- Costs: 0.045% taker fee + 0.02% slippage per side (0.13% round trip). Funding not included.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .fsvzo import DOT, fsvzo

TF = {"1m": "1min", "3m": "3min", "5m": "5min", "15m": "15min", "30m": "30min", "1h": "1h", "4h": "4h"}
TF_MIN = {"1m": 1, "3m": 3, "5m": 5, "15m": 15, "30m": 30, "1h": 60, "4h": 240}
import os
FEE = float(os.environ.get("LAB_FEE", "0.00045"))
SLIP = float(os.environ.get("LAB_SLIP", "0.0002"))
COLOR = {"green": 1, "red": -1, "grey": 0}


def resample(df1m: pd.DataFrame, tf: str) -> pd.DataFrame:
    if tf == "1m":
        return df1m.copy()
    r = df1m.resample(TF[tf], label="left", closed="left")
    out = pd.DataFrame({"open": r["open"].first(), "high": r["high"].max(), "low": r["low"].min(),
                        "close": r["close"].last(), "volume": r["volume"].sum()}).dropna()
    return out.iloc[:-1]  # last bucket may be incomplete


def indicator(bars: pd.DataFrame) -> pd.DataFrame:
    ind = fsvzo(bars)
    # "dot": perpbot's state colours (overbought counts as red even while rising).
    # "line": the chart's line colour - green while FSVZO is rising, red while falling.
    ind["dot"] = ind["state"].map(DOT).map(COLOR).fillna(0).astype(int)
    ind["line"] = np.where(ind["fsvzo"].isna(), 0, np.where(ind["rising"], 1, -1)).astype(int)
    return ind


def align(entry: pd.DataFrame, entry_tf: str, htf_ind: pd.DataFrame, htf: str) -> pd.DataFrame:
    """For every entry-TF candle, the latest higher-TF candle that had closed by its close."""
    left = pd.DataFrame({"t": entry.index + pd.Timedelta(minutes=TF_MIN[entry_tf])})
    right = htf_ind[["fsvzo", "line", "dot", "state"]].copy()
    right["t"] = htf_ind.index + pd.Timedelta(minutes=TF_MIN[htf])
    m = pd.merge_asof(left, right.sort_values("t"), on="t", direction="backward")
    m.index = entry.index
    return m[["fsvzo", "line", "dot", "state"]]


@dataclass
class Trade:
    side: int
    i_in: int
    i_out: int
    p_in: float
    p_out: float
    net: float
    mae: float
    mfe: float
    bars: int
    reason: str


def simulate(o, h, l, c, le, se, lx, sx, stop=None, take=None, max_hold=None, min_hold=1) -> list[Trade]:
    """Signals at bar i close -> fill at open[i+1]. Opposite entry also exits (and reverses).

    min_hold: signal exits (not stops/takes) are ignored until the trade has lived this many
    candles - a guard against whipsaw exits on the first opposite dot."""
    n = len(c)
    trades: list[Trade] = []
    pos = 0
    i_in = 0
    p_in = 0.0
    lo = hi = 0.0
    i = 0
    while i < n - 1:
        if pos != 0:
            # intrabar stop / take on bar i (bars after the entry bar's open)
            if i > i_in:
                hi = max(hi, h[i]); lo = min(lo, l[i])
                hit = None
                if stop is not None:
                    sp = p_in * (1 - stop) if pos > 0 else p_in * (1 + stop)
                    if (pos > 0 and l[i] <= sp) or (pos < 0 and h[i] >= sp):
                        hit = (sp, "stop")
                if hit is None and take is not None:
                    tp = p_in * (1 + take) if pos > 0 else p_in * (1 - take)
                    if (pos > 0 and h[i] >= tp) or (pos < 0 and l[i] <= tp):
                        hit = (tp, "take")
                if hit is not None:
                    trades.append(_close(pos, i_in, i, p_in, hit[0], lo, hi, hit[1]))
                    pos = 0
                    i += 1
                    continue
            ex = (pos > 0 and (lx[i] or se[i])) or (pos < 0 and (sx[i] or le[i]))
            if i - i_in + 1 < min_hold:
                ex = False
            if max_hold is not None and i - i_in >= max_hold:
                ex = True
            if ex:
                trades.append(_close(pos, i_in, i + 1, p_in, o[i + 1], min(lo, o[i + 1]), max(hi, o[i + 1]), "signal"))
                pos = 0
                # reverse into the opposite signal at the same open
                if le[i] and not lx[i]:
                    pos, i_in, p_in = 1, i + 1, o[i + 1]
                    lo = hi = p_in
                elif se[i] and not sx[i]:
                    pos, i_in, p_in = -1, i + 1, o[i + 1]
                    lo = hi = p_in
                i += 1
                continue
        else:
            if le[i]:
                pos, i_in, p_in = 1, i + 1, o[i + 1]
                lo = hi = p_in
            elif se[i]:
                pos, i_in, p_in = -1, i + 1, o[i + 1]
                lo = hi = p_in
        i += 1
    return trades


def _close(pos, i_in, i_out, p_in, p_out, lo, hi, reason) -> Trade:
    fill_in = p_in * (1 + SLIP * pos)
    fill_out = p_out * (1 - SLIP * pos)
    gross = pos * (fill_out / fill_in - 1)
    net = gross - 2 * FEE
    if pos > 0:
        mae, mfe = (p_in - lo) / p_in, (hi - p_in) / p_in
    else:
        mae, mfe = (hi - p_in) / p_in, (p_in - lo) / p_in
    return Trade(pos, i_in, i_out, p_in, p_out, net, max(mae, 0.0), max(mfe, 0.0), i_out - i_in, reason)


def equity(trades: list[Trade], lev: float = 1.0, mmr: float = 0.005) -> dict:
    """Compound full-equity positions at `lev`. Liquidation if adverse move >= 1/lev - mmr."""
    eq, peak, mdd, blown = 1.0, 1.0, 0.0, False
    liq = (1 / lev - mmr) if lev > 1 else 9.9
    for t in trades:
        if t.mae >= liq:
            eq *= 0.0
            blown = True
        else:
            eq *= max(0.0, 1 + lev * t.net)
        peak = max(peak, eq)
        mdd = max(mdd, 1 - eq / peak if peak > 0 else 1)
        if eq <= 0:
            break
    return {"ret": eq - 1, "mdd": mdd, "blown": blown}


def stats(trades: list[Trade], days: float, bar_min: int, false_bars: int = 3) -> dict:
    if not trades:
        return {"n": 0}
    net = np.array([t.net for t in trades])
    wins, losses = net[net > 0].sum(), -net[net < 0].sum()
    false = [t for t in trades if t.net < 0 and t.bars <= false_bars and t.reason == "signal"]
    e1 = equity(trades, 1)
    return {
        "n": len(trades),
        "per_day": len(trades) / max(days, 1e-9),
        "win": float((net > 0).mean()),
        "avg": float(net.mean()),
        "pf": float(wins / losses) if losses > 0 else float("inf"),
        "ret1x": e1["ret"],
        "mdd1x": e1["mdd"],
        "hold_h": float(np.mean([t.bars for t in trades]) * bar_min / 60),
        "false_pct": len(false) / len(trades),
        "false_loss_share": float(-sum(t.net for t in false) / losses) if losses > 0 else 0.0,
        "mae_avg": float(np.mean([t.mae for t in trades])),
        "mfe_avg": float(np.mean([t.mfe for t in trades])),
    }
