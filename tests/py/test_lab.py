"""python3 -m pytest tests/py  (or: python3 tests/py/test_lab.py)"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from lab.engine import FEE, SLIP, align, indicator, resample, simulate  # noqa: E402


def _bars(n=600, seed=1):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2026-01-01", periods=n, freq="1min", tz="UTC")
    c = 100 + np.cumsum(rng.normal(0, 0.1, n))
    return pd.DataFrame({"open": c, "high": c + 0.05, "low": c - 0.05, "close": c,
                         "volume": rng.uniform(1, 5, n)}, index=idx)


def test_align_uses_only_closed_higher_tf_candles():
    df = _bars()
    e = resample(df, "15m")
    h = indicator(resample(df, "1h"))
    a = align(e, "15m", h, "1h")
    for t in e.index:
        close_e = t + pd.Timedelta(minutes=15)
        src = h.index[h.index + pd.Timedelta(hours=1) <= close_e]
        if len(src):
            assert a.loc[t, "fsvzo"] == h.loc[src[-1], "fsvzo"] or (np.isnan(a.loc[t, "fsvzo"]) and np.isnan(h.loc[src[-1], "fsvzo"]))
        else:
            assert np.isnan(a.loc[t, "fsvzo"])


def test_signal_fills_next_open_with_costs():
    o = [100, 101, 102, 103, 104]
    h = [x + 0.5 for x in o]
    l = [x - 0.5 for x in o]
    c = o
    le = [True, False, False, False, False]
    lx = [False, False, True, False, False]
    f = [False] * 5
    tr = simulate(o, h, l, c, le, f, lx, f)
    assert len(tr) == 1
    t = tr[0]
    assert t.p_in == 101 and t.p_out == 103  # filled at the next opens, not the signal candle
    exp = (103 * (1 - SLIP)) / (101 * (1 + SLIP)) - 1 - 2 * FEE
    assert abs(t.net - exp) < 1e-12


def test_stop_hits_before_signal():
    o = [100, 100, 100, 100]
    h = [100, 100, 100, 100]
    l = [100, 100, 98, 100]
    le = [True, False, False, False]
    f = [False] * 4
    tr = simulate(o, h, l, o, le, f, f, f, stop=0.01)
    assert tr[0].reason == "stop" and tr[0].p_out == 99.0


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
