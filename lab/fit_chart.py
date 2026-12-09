"""Fit FSVZO settings to values read off the TradingView screenshots (BTCUSDT.P, Dec 8-9 2026).

Targets: 3m labels -49.4 / 63.6 and 1H values (-61 read off the chart, 91.4 and -12.5 labels).
Uses Binance 3m (lab.data) and OKX 1H (fetched live, it covers today). Prints the best settings."""
import sys, json, urllib.request, time, itertools
import os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
from lab.fsvzo import fourier_smooth, vzo, ema
from lab.data import load
from lab.engine import resample
def okx(bar, n):
    rows=[]; after=None
    for _ in range(n):
        u=f"https://www.okx.com/api/v5/market/history-candles?instId=BTC-USDT-SWAP&bar={bar}&limit=100"+(f"&after={after}" if after else "")
        d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"r"}),timeout=30))["data"]
        if not d: break
        rows+=d; after=d[-1][0]; time.sleep(0.15)
    df=pd.DataFrame(rows,columns=["t","open","high","low","close","vol","volCcy","volQ","confirm"])
    df["t"]=pd.to_datetime(df.t.astype(int),unit="ms",utc=True)
    for c in ["open","high","low","close","volCcy"]: df[c]=df[c].astype(float)
    return df.drop_duplicates("t").sort_values("t").set_index("t").rename(columns={"volCcy":"volume"})
h1 = okx("1H", 5)
m3 = resample(load("BTC"), "3m").loc["2026-12-07":"2026-12-08 12:21"]
def osc(df, win, harm, length, smooth, src="close"):
    s = df[src] if src in df else (df.high+df.low+df.close)/3
    sm = fourier_smooth(s, win, harm)
    return ema(vzo(sm, df["volume"], length), smooth)
T = pd.Timestamp
targets = [  # (frame, time UTC, chart value, weight)
    ("m3", T("2026-12-08 10:48", tz="UTC"), -49.4, 1.0),    # 05:48 ET green dot, label -49.4
    ("m3", T("2026-12-08 11:15", tz="UTC"), 63.6, 1.0),     # 06:15 ET red dot, label 63.6
    ("h1", T("2026-12-08 17:00", tz="UTC"), -61.0, 1.0),    # Dec 8 12:00 ET green dot (read off chart)
    ("h1", T("2026-12-09 17:00", tz="UTC"), 91.4, 0.5),     # Dec 9 12:45 ET current (forming bar)
    ("h1", T("2026-12-09 05:00", tz="UTC"), -12.5, 0.7),    # Dec 9 00:00 ET green dot, label -12.5
]
res=[]
for win, harm, length, smooth in itertools.product((8,12,16,20,24,32,40,48,64),(1,2,3,4,5,6,8),(7,10,14,20,28),(1,2,3,5)):
    if harm*2 >= win: continue
    o = {"m3": osc(m3, win, harm, length, smooth), "h1": osc(h1, win, harm, length, smooth)}
    err = 0; vals=[]
    for f, t, v, w in targets:
        # allow +/- 1 bar of timing slack: take the closest value within the window
        s = o[f]; i = s.index.get_indexer([t], method="nearest")[0]
        cand = s.iloc[max(0,i-1):i+2].to_numpy()
        best = cand[np.nanargmin(np.abs(cand - v))]
        err += w * (best - v) ** 2; vals.append(round(float(best),1))
    res.append((err, win, harm, length, smooth, vals))
res.sort()
print("targets:", [t[2] for t in targets])
print("perpbot defaults (32,4,14,3):", [r for r in res if r[1:5]==(32,4,14,3)][0])
for r in res[:12]: print(r)
