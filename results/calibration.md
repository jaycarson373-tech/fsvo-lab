# Calibration: does lab/fsvzo.py match the FSVZO on your TradingView chart?

Chart = BTCUSDT.P on TradingView, Eastern time (UTC-5). Its 1H candle "Dec 8 04:00" (O 47,782.1 H 48,016.2 L 47,500.0 C 47,511.2) is the Dec 8 09:00 UTC candle; prices differ by a few dollars from Binance/OKX/Bitget/Gate/MEXC/BingX/KuCoin/Kraken/Phemex/Blofin, so the chart is most likely on Bybit (blocked from this server).

## Setting search (lab/fit_chart.py)

Targets: 3m -49.4 (05:48 ET green dot) and 63.6 (06:15 ET red dot) from labels on the 3m screenshot; 1H about -61 (Dec 8 12:00 ET, read off the chart), 91.4 (Dec 9 12:45 ET, label) and -12.5 (Dec 9 00:00 ET, label). Format: (error, fourier window, harmonics, VZO length, smoothing, [values at the 5 targets]).

```
targets: [-49.4, 63.6, -61.0, 91.4, -12.5]
perpbot defaults (32,4,14,3): (np.float64(2928.712554550256), 32, 4, 14, 3, [-49.4, 61.2, -17.8, 83.1, 25.6])
(np.float64(107.37843072561033), 32, 8, 10, 1, [-51.2, 58.3, -53.0, 91.9, -16.5])
(np.float64(108.29954431334914), 32, 8, 7, 1, [-53.5, 68.7, -66.3, 94.9, -19.1])
(np.float64(142.54244073225018), 24, 5, 7, 5, [-48.0, 57.9, -57.0, 92.0, -1.1])
(np.float64(143.37980932775827), 16, 2, 10, 1, [-57.2, 71.4, -58.3, 87.8, -15.8])
(np.float64(148.0546307720478), 16, 5, 10, 2, [-49.3, 59.1, -66.3, 87.6, -24.0])
(np.float64(149.87622704357526), 32, 2, 7, 5, [-47.5, 64.7, -50.3, 92.6, -19.0])
(np.float64(151.1333106188318), 32, 8, 7, 2, [-37.8, 62.3, -58.5, 93.9, -15.4])
(np.float64(179.3109359024058), 16, 5, 7, 3, [-52.4, 66.4, -56.7, 91.0, -26.8])
(np.float64(185.1195880700868), 24, 5, 10, 3, [-45.0, 57.3, -56.5, 91.7, -0.2])
(np.float64(186.35336207592076), 32, 2, 10, 3, [-45.4, 60.3, -53.3, 92.1, -24.4])
(np.float64(188.52186207265424), 12, 1, 7, 3, [-55.9, 58.7, -60.3, 98.4, -0.7])
(np.float64(194.0808218169312), 16, 4, 10, 2, [-50.3, 66.3, -49.7, 92.7, -21.5])
```

## Cascade rerun with each fitting setting on 1h/4h (lab/sensitivity.py)

```
15m/1h/4h cascade, exit on opposite dot. OOS return avg/coin (coins up) | trades
[15m default] perpbot default (32,4,14,3)  | both/hold1/line:  -61.9% (0/3) n=2066 | long/hold1/line:  -32.7% (0/3) n=1086 | long/hold5/line:  -26.3% (0/3) n=921 | long/hold5/dot:   +7.0% (2/3) n=185
[15m default] fit A (32,8,10,1)            | both/hold1/line:  -61.6% (0/3) n=1956 | long/hold1/line:  -32.2% (0/3) n=943 | long/hold5/line:  -30.6% (0/3) n=842 | long/hold5/dot:   +4.0% (2/3) n=197
[15m default] fit B (32,8,7,1)             | both/hold1/line:  -61.6% (0/3) n=1956 | long/hold1/line:  -32.2% (0/3) n=943 | long/hold5/line:  -30.6% (0/3) n=842 | long/hold5/dot:   +4.1% (3/3) n=240
[15m default] fit C (24,5,7,5)             | both/hold1/line:  -58.8% (0/3) n=2022 | long/hold1/line:  -38.7% (0/3) n=1053 | long/hold5/line:  -33.0% (0/3) n=899 | long/hold5/dot:   +6.3% (3/3) n=145
[15m default] fit D (16,2,10,1)            | both/hold1/line:  -54.2% (0/3) n=2096 | long/hold1/line:  -29.2% (0/3) n=980 | long/hold5/line:  -27.0% (0/3) n=849 | long/hold5/dot:   -7.6% (1/3) n=270
[15m same as HTF] perpbot default (32,4,14,3)  | both/hold1/line:  -61.9% (0/3) n=2066 | long/hold1/line:  -32.7% (0/3) n=1086 | long/hold5/line:  -26.3% (0/3) n=921 | long/hold5/dot:   +7.0% (2/3) n=185
[15m same as HTF] fit A (32,8,10,1)            | both/hold1/line:  -82.2% (0/3) n=3701 | long/hold1/line:  -54.3% (0/3) n=1828 | long/hold5/line:  -47.6% (0/3) n=1266 | long/hold5/dot:   -1.0% (2/3) n=214
[15m same as HTF] fit B (32,8,7,1)             | both/hold1/line:  -82.2% (0/3) n=3701 | long/hold1/line:  -54.3% (0/3) n=1828 | long/hold5/line:  -47.6% (0/3) n=1266 | long/hold5/dot:   -3.0% (0/3) n=247
[15m same as HTF] fit C (24,5,7,5)             | both/hold1/line:  -69.1% (0/3) n=2686 | long/hold1/line:  -47.7% (0/3) n=1406 | long/hold5/line:  -39.7% (0/3) n=1031 | long/hold5/dot:  -12.4% (0/3) n=151
[15m same as HTF] fit D (16,2,10,1)            | both/hold1/line:  -62.5% (0/3) n=2626 | long/hold1/line:  -40.4% (0/3) n=1277 | long/hold5/line:  -31.6% (0/3) n=1019 | long/hold5/dot:   -5.1% (1/3) n=251
```
