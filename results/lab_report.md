# FSVZO strategy lab

Run 2026-12-09 19:13 UTC · coins BTC, ETH, SOL (Binance USD-M perps, 1m tape) · 2025-12-01 → 2026-12-08

- **Indicator:** `lab/fsvzo.py`, copied unchanged from perpbot (which carried it over unchanged from the FSVO repo). Green dot = strong_bull / bull / oversold, red dot = strong_bear / bear / overbought, grey = noise-gated.
- **No look-ahead:** higher-timeframe colours are taken only from candles that had already closed. Signals at a candle close, filled at the next open.
- **Costs:** 0.045% taker fee + 0.02% slippage per side. Funding not included. Returns compound full equity at 1x unless stated.
- **IS / OOS:** strategies are ranked on data before **2026-08-06** (in-sample). The **OOS** columns are the data after that, never used for ranking. **OOS is the column that matters.**
- **False entry:** a losing trade closed by the opposite dot within 3 entry candles (a whipsaw).

## Findings in plain words

1. **Does the code match your chart?** On **3m, exactly**: with perpbot's default settings (32, 4, 14, 3) it hits the -49.4 label on your Dec 8 screenshot to the decimal, plus the 63.6 top and the dot times. On **1H, no**: your chart is faster (about -61 vs -18 on Dec 8 at 12:00 ET, 91.4 vs 81 on Dec 9). Several faster settings fit your 1H (see `results/calibration.md`). Your indicator probably adjusts its lengths by timeframe. **The verdict below holds under every setting that fits**: rerun with each one, the cascade still loses (-54% to -82% both sides).
2. **Your cascade (4h green + 1h green → 15m flip) loses money after fees**: -62% OOS trading both sides, 0 of 3 coins up. 54% of entries are false (the 15m line flips back within 3 candles), and those cause 77% of all losses. Average hold is under an hour.
3. **The problem is the 15m flip, not the filter.** Trades that last 1-3 candles win 2-14% of the time. Trades that last 5+ win 50-96%. Ignoring the opposite dot for the first 5-8 candles helps every time (-62% → -45%), but not enough to make it profitable.
4. **1m, 3m and 5m entries get destroyed by fees.** 16-90 trades a day at 0.13% round trip each.
5. **No strategy here made money consistently.** The 15 strategies that ranked best before Aug 6 all lost after it. Leverage only multiplies the losses: at 10x several got liquidated.
6. **The only lead:** perpbot's dot colours (which grey out noisy bars) + longs only + hold at least 3-5 candles made +6.5-7% OOS on 2 of 3 coins. But the same setup lost about -29% before Aug 6, so that's not a proven edge. Paper/testnet only.
7. **The filters that cut losses most:** only enter when |noise ratio| ≥ 0.5 (-62% → -11%), or when 4h FSVZO is past ±15 in the trade direction (→ -31%). Mostly because they cut the number of trades.
8. **Context:** this was a bear year (BTC ~90k → ~47k, ETH ~3,000 → ~1,430, SOL ~134 → ~60). Results can look different in a bull market.

## Your cascade: 4h green + 1h green → long on the 15m green dot (mirror for shorts)

| Exit | Side | OOS return (avg/coin) | Coins up | OOS trades | Win | Avg/trade | Profit factor | Max DD | False entries | Share of losses from false entries | Avg hold |
|---|---|---|---|---|---|---|---|---|---|---|---|
| opposite dot | both | -61.9% | 0/3 | 2066 | 24% | -0.139% | 0.48 | -66.8% | 54% | 75% | 0.9h |
| opposite dot | long | -32.7% | 0/3 | 1086 | 24% | -0.108% | 0.55 | -38.6% | 51% | 74% | 0.9h |
| opposite dot | short | -43.6% | 0/3 | 980 | 24% | -0.174% | 0.42 | -48.8% | 57% | 77% | 0.8h |
| opposite dot, 1% stop / 3% take | both | -63.2% | 0/3 | 2065 | 24% | -0.145% | 0.46 | -70.0% | 51% | 65% | 0.8h |
| opposite dot, 1% stop / 3% take | long | -37.0% | 0/3 | 1086 | 24% | -0.127% | 0.48 | -42.7% | 48% | 61% | 0.9h |
| opposite dot, 1% stop / 3% take | short | -41.7% | 0/3 | 980 | 24% | -0.164% | 0.44 | -48.0% | 55% | 69% | 0.8h |
| 1st HTF stops agreeing | both | -45.1% | 0/3 | 1099 | 28% | -0.162% | 0.61 | -58.0% | 14% | 12% | 2.8h |
| 1st HTF stops agreeing | long | -17.3% | 0/3 | 557 | 30% | -0.100% | 0.74 | -32.0% | 14% | 13% | 2.9h |
| 1st HTF stops agreeing | short | -34.1% | 0/3 | 542 | 26% | -0.225% | 0.51 | -40.7% | 14% | 11% | 2.6h |
| 1% stop / 2% take only | both | -25.7% | 0/3 | 871 | 36% | -0.097% | 0.85 | -48.3% | 0% | 0% | 7.0h |
| 1% stop / 2% take only | long | -24.3% | 0/3 | 402 | 31% | -0.193% | 0.75 | -39.1% | 0% | 0% | 10.5h |
| 1% stop / 2% take only | short | +1.1% | 2/3 | 401 | 38% | +0.015% | 1.03 | -20.5% | 0% | 0% | 9.2h |

## The same cascade idea on every timeframe stack (exit = opposite dot, both sides)

| Entry / 1st HTF / 2nd HTF | OOS return | Coins up | OOS trades | Trades/day | Win | Avg/trade | PF | Max DD | False entries |
|---|---|---|---|---|---|---|---|---|---|
| 15m/1h/4h | -61.9% | 0/3 | 2066 | 5.5 | 24% | -0.139% | 0.48 | -66.8% | 54% |
| 1h/4h | -34.1% | 0/3 | 1083 | 2.9 | 33% | -0.111% | 0.74 | -47.6% | 49% |
| 1m/5m/15m | -100.0% | 0/3 | 33710 | 90.4 | 10% | -0.132% | 0.12 | -100.0% | 54% |
| 3m/15m/1h | -99.3% | 0/3 | 10712 | 28.7 | 16% | -0.138% | 0.23 | -99.4% | 55% |
| 5m/15m/1h | -93.4% | 0/3 | 6154 | 16.5 | 19% | -0.132% | 0.33 | -93.9% | 52% |
| 5m/1h/4h | -96.1% | 0/3 | 7074 | 19.0 | 19% | -0.138% | 0.32 | -96.9% | 51% |

## Top 15 strategies (ranked on IS, judged on OOS)

| # | Stack | Rule | Exit | Side | IS return | **OOS return** | Coins up | OOS trades | Win | PF | Max DD | False entries |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1h/4h | dot flip + 1st higher TF agrees | 1st HTF stops agreeing | both | +21.2% | **-11.8%** | 1/3 | 471 | 35% | 0.96 | -47.1% | 9% |
| 2 | 1h/4h | fade, and the 1st HTF is past ±40 too | opposite dot | both | -0.0% | **-8.6%** | 0/3 | 125 | 40% | 0.70 | -17.0% | 28% |
| 3 | 15m/1h/4h | cascade, only strong state + 1st HTF beyond ±15 | 1st HTF stops agreeing | both | -10.0% | **-8.8%** | 0/3 | 138 | 29% | 0.60 | -17.9% | 11% |
| 4 | 15m/1h/4h | cascade, only strong state + 1st HTF beyond ±15 | opposite dot | both | -10.9% | **-9.4%** | 0/3 | 159 | 23% | 0.39 | -11.4% | 55% |
| 5 | 1h/4h | 1st HTF agrees + entry TF came from the opposite 40 zone | opposite dot, 1% stop / 3% take | both | -12.2% | **-5.5%** | 0/3 | 115 | 35% | 0.61 | -8.4% | 26% |
| 6 | 1h/4h | 1st HTF agrees + entry TF came from the opposite 40 zone | opposite dot | both | -12.4% | **-6.4%** | 1/3 | 115 | 37% | 0.62 | -14.3% | 32% |
| 7 | 1h/4h | dot at an extreme (±60) on the entry TF, trade the reversal | opposite dot | both | -14.5% | **-11.3%** | 0/3 | 251 | 40% | 0.77 | -28.8% | 23% |
| 8 | 5m/1h/4h | dot flip + both higher TFs agree | 1st HTF stops agreeing | short | -14.9% | **-33.8%** | 0/3 | 701 | 28% | 0.61 | -50.3% | 2% |
| 9 | 5m/1h/4h | cascade, only strong state + 1st HTF beyond ±15 | 1st HTF stops agreeing | both | -15.0% | **-8.4%** | 0/3 | 271 | 29% | 0.77 | -19.8% | 3% |
| 10 | 15m/1h/4h | dot flip + both higher TFs agree | 1% stop / 2% take only | short | -16.5% | **+1.1%** | 2/3 | 401 | 38% | 1.03 | -20.5% | 0% |
| 11 | 5m/1h/4h | dot flip + both higher TFs agree | 1% stop / 2% take only | short | -16.6% | **-2.1%** | 1/3 | 616 | 38% | 1.00 | -27.3% | 0% |
| 12 | 1h/4h | dot at an extreme (±60) on the entry TF, trade the reversal | opposite dot, 1% stop / 3% take | both | -17.1% | **-6.6%** | 0/3 | 251 | 37% | 0.87 | -25.9% | 15% |
| 13 | 15m/1h/4h | fade, and the 1st HTF is past ±40 too | opposite dot | both | -21.1% | **-12.0%** | 0/3 | 359 | 34% | 0.67 | -19.8% | 25% |
| 14 | 15m/1h/4h | dot flip + both higher TFs agree | 1st HTF stops agreeing | short | -21.8% | **-34.1%** | 0/3 | 542 | 26% | 0.51 | -40.7% | 14% |
| 15 | 15m/1h/4h | 1st HTF agrees + entry TF came from the opposite 40 zone | opposite dot | both | -26.1% | **-21.0%** | 0/3 | 476 | 27% | 0.48 | -26.9% | 36% |

## Best by OOS (hindsight view — for spotting patterns, not for picking)

| Stack | Rule | Exit | Side | IS return | OOS return | Coins up | OOS trades | PF |
|---|---|---|---|---|---|---|---|---|
| 15m/1h/4h | dot flip + both higher TFs agree | 1% stop / 2% take only | short | -16.5% | +1.1% | 2/3 | 401 | 1.03 |
| 5m/1h/4h | dot flip + both higher TFs agree | 1% stop / 2% take only | short | -16.6% | -2.1% | 1/3 | 616 | 1.00 |
| 1h/4h | 1st HTF agrees + entry TF came from the opposite 40 zone | opposite dot, 1% stop / 3% take | both | -12.2% | -5.5% | 0/3 | 115 | 0.61 |
| 1h/4h | 1st HTF agrees + entry TF came from the opposite 40 zone | opposite dot | both | -12.4% | -6.4% | 1/3 | 115 | 0.62 |
| 1h/4h | dot at an extreme (±60) on the entry TF, trade the reversal | opposite dot, 1% stop / 3% take | both | -17.1% | -6.6% | 0/3 | 251 | 0.87 |
| 5m/1h/4h | cascade, only strong state + 1st HTF beyond ±15 | 1st HTF stops agreeing | both | -15.0% | -8.4% | 0/3 | 271 | 0.77 |
| 1h/4h | fade, and the 1st HTF is past ±40 too | opposite dot | both | -0.0% | -8.6% | 0/3 | 125 | 0.70 |
| 15m/1h/4h | cascade, only strong state + 1st HTF beyond ±15 | 1st HTF stops agreeing | both | -10.0% | -8.8% | 0/3 | 138 | 0.60 |
| 15m/1h/4h | cascade, only strong state + 1st HTF beyond ±15 | opposite dot | both | -10.9% | -9.4% | 0/3 | 159 | 0.39 |
| 5m/15m/1h | dot flip + both higher TFs agree | 1% stop / 2% take only | short | -37.1% | -10.2% | 0/3 | 723 | 0.95 |

## Leverage on the top 8 (OOS only, average per coin, full equity per trade)

| Stack | Rule | Exit | Side | 1x | 3x | 5x | 10x |
|---|---|---|---|---|---|---|---|
| 1h/4h | dot flip + 1st higher TF agrees | 1st HTF stops agreeing | both | -11.8% | -39.0% | -62.5% | -99.9% 💀×2 |
| 1h/4h | fade, and the 1st HTF is past ±40 too | opposite dot | both | -8.6% | -26.2% | -43.1% | -76.9% |
| 15m/1h/4h | cascade, only strong state + 1st HTF beyond ±15 | 1st HTF stops agreeing | both | -8.8% | -25.0% | -39.2% | -66.2% |
| 15m/1h/4h | cascade, only strong state + 1st HTF beyond ±15 | opposite dot | both | -9.4% | -26.0% | -40.1% | -66.0% |
| 1h/4h | 1st HTF agrees + entry TF came from the opposite 40 zone | opposite dot, 1% stop / 3% take | both | -5.5% | -16.3% | -26.7% | -50.3% |
| 1h/4h | 1st HTF agrees + entry TF came from the opposite 40 zone | opposite dot | both | -6.4% | -18.5% | -29.8% | -55.6% 💀×1 |
| 1h/4h | dot at an extreme (±60) on the entry TF, trade the reversal | opposite dot | both | -11.3% | -33.0% | -52.0% | -83.6% |
| 5m/1h/4h | dot flip + both higher TFs agree | 1st HTF stops agreeing | short | -33.8% | -72.5% | -89.4% | -99.3% |

💀×N = that many coins hit liquidation (adverse move ≥ 1/leverage − 0.5% before the exit).

## False-entry study (your 15m / 1h / 4h cascade, full history)

6269 trades. **54% are false entries**, and they cause **77% of all losses**.

### How long the trade lasted vs how it did
| 15m candles held | Trades | Avg net | Win rate |
|---|---|---|---|
| 1 | 1295 | -0.351% | 2% |
| 2 | 1144 | -0.374% | 6% |
| 3 | 1171 | -0.286% | 14% |
| 4 | 992 | -0.144% | 30% |
| 5 | 765 | +0.092% | 50% |
| 6 | 372 | +0.279% | 64% |
| 7 | 176 | +0.380% | 68% |
| 8 | 124 | +0.718% | 77% |
| 9 | 70 | +0.752% | 87% |
| 10 | 53 | +0.988% | 91% |
| 11 | 39 | +0.845% | 90% |
| 12+ | 68 | +1.847% | 96% |

### 15m FSVZO at entry (signed in trade direction)
| Bucket | Trades | Avg net | Win rate | False-entry rate |
|---|---|---|---|---|
| (-200, 0] | 1949 | -0.122% | 28% | 47% |
| (0, 15] | 1146 | -0.125% | 25% | 55% |
| (15, 30] | 1212 | -0.138% | 23% | 57% |
| (30, 40] | 709 | -0.119% | 24% | 58% |
| (40, 60] | 910 | -0.131% | 24% | 58% |
| (60, 200] | 343 | -0.039% | 30% | 55% |

### 15m |noise ratio| at entry
| Bucket | Trades | Avg net | Win rate | False-entry rate |
|---|---|---|---|---|
| (0.0, 0.25] | 4396 | -0.113% | 26% | 53% |
| (0.25, 0.5] | 1334 | -0.137% | 25% | 53% |
| (0.5, 0.75] | 370 | -0.172% | 25% | 58% |
| (0.75, 1.01] | 169 | -0.113% | 30% | 54% |

### 1h FSVZO at entry (signed)
| Bucket | Trades | Avg net | Win rate | False-entry rate |
|---|---|---|---|---|
| (-200, 0] | 1803 | -0.141% | 26% | 52% |
| (0, 15] | 939 | -0.107% | 25% | 52% |
| (15, 40] | 1584 | -0.122% | 25% | 55% |
| (40, 60] | 1097 | -0.118% | 27% | 54% |
| (60, 200] | 846 | -0.103% | 25% | 57% |

### 4h FSVZO at entry (signed)
| Bucket | Trades | Avg net | Win rate | False-entry rate |
|---|---|---|---|---|
| (-200, 0] | 2834 | -0.118% | 26% | 52% |
| (0, 15] | 929 | -0.167% | 22% | 58% |
| (15, 40] | 1298 | -0.123% | 24% | 54% |
| (40, 60] | 676 | -0.093% | 27% | 55% |
| (60, 200] | 532 | -0.099% | 31% | 52% |

### Time of day
| Bucket | Trades | Avg net | Win rate | False-entry rate |
|---|---|---|---|---|
| 00-04 UTC | 1023 | -0.118% | 26% | 54% |
| 04-08 UTC | 1105 | -0.113% | 25% | 56% |
| 08-12 UTC | 1028 | -0.119% | 26% | 51% |
| 12-16 UTC | 1019 | -0.119% | 28% | 51% |
| 16-20 UTC | 1148 | -0.114% | 24% | 53% |
| 20-24 UTC | 946 | -0.152% | 25% | 56% |

### Filters tested on the cascade (each added on its own)
| Filter | Trades (all) | Win | Avg/trade | Return all (avg/coin) | **OOS return** | False entries |
|---|---|---|---|---|---|---|
| none (baseline) | 6269 | 26% | -0.122% | -92.5% | **-61.9%** | 54% |
| entry |noise| >= 0.5 | 539 | 27% | -0.153% | -24.3% | **-10.7%** | 57% |
| entry FSVZO beyond ±15 in the trade direction | 3174 | 25% | -0.121% | -72.3% | **-43.2%** | 57% |
| entry FSVZO NOT already past ±40 (not late) | 5016 | 25% | -0.126% | -88.2% | **-51.0%** | 53% |
| 1h FSVZO beyond ±15 in the trade direction | 3527 | 25% | -0.116% | -74.9% | **-43.9%** | 55% |
| 4h FSVZO beyond ±15 in the trade direction | 2506 | 26% | -0.110% | -60.8% | **-31.4%** | 54% |
| 1h NOT stretched (1h FSVZO < 40 in the trade direction) | 4326 | 25% | -0.127% | -84.1% | **-49.7%** | 53% |

## Colour definition check (15m / 1h / 4h cascade, OOS)

Everything above uses the **line colour** (green while FSVZO rises, red while it falls), like the chart. perpbot's **dot colours** also count overbought as red and oversold as green.

| Exit | Side | Line colour: OOS return | trades | Dot colour: OOS return | trades |
|---|---|---|---|---|---|
| opposite dot | both | -61.9% | 2066 | -13.2% | 342 |
| opposite dot | long | -32.7% | 1086 | +4.0% | 196 |
| opposite dot | short | -43.6% | 980 | -16.4% | 146 |
| 1st HTF stops agreeing | both | -45.1% | 1099 | -10.9% | 303 |
| 1st HTF stops agreeing | long | -17.3% | 557 | -1.2% | 171 |
| 1st HTF stops agreeing | short | -34.1% | 542 | -9.8% | 132 |

## Fixing the whipsaws: minimum hold (15m / 1h / 4h cascade, exit on opposite dot)

The opposite dot is ignored for the first N 15m candles of each trade.

| Colours | Side | Min hold | IS return | **OOS return** | Coins up (OOS) | OOS trades | OOS win |
|---|---|---|---|---|---|---|---|
| line | both | 1 | -80.0% | **-61.9%** | 0/3 | 2066 | 24% |
| line | both | 3 | -75.9% | **-60.9%** | 0/3 | 1899 | 28% |
| line | both | 5 | -72.3% | **-55.0%** | 0/3 | 1735 | 31% |
| line | both | 8 | -64.1% | **-45.0%** | 0/3 | 1433 | 35% |
| line | long | 1 | -55.7% | **-32.7%** | 0/3 | 1086 | 24% |
| line | long | 3 | -53.4% | **-30.7%** | 0/3 | 1013 | 28% |
| line | long | 5 | -51.8% | **-26.3%** | 0/3 | 921 | 31% |
| line | long | 8 | -50.5% | **-18.6%** | 0/3 | 754 | 38% |
| line | short | 1 | -54.9% | **-43.6%** | 0/3 | 980 | 24% |
| line | short | 3 | -48.2% | **-43.9%** | 0/3 | 890 | 28% |
| line | short | 5 | -41.2% | **-39.6%** | 0/3 | 820 | 31% |
| line | short | 8 | -27.6% | **-33.6%** | 0/3 | 692 | 32% |
| dot | both | 1 | -35.6% | **-13.2%** | 0/3 | 342 | 37% |
| dot | both | 3 | -36.8% | **-10.6%** | 1/3 | 341 | 40% |
| dot | both | 5 | -36.2% | **-10.0%** | 1/3 | 326 | 42% |
| dot | both | 8 | -37.9% | **-7.4%** | 1/3 | 302 | 47% |
| dot | long | 1 | -27.8% | **+4.0%** | 2/3 | 196 | 42% |
| dot | long | 3 | -29.2% | **+6.5%** | 2/3 | 195 | 44% |
| dot | long | 5 | -28.6% | **+7.0%** | 2/3 | 185 | 47% |
| dot | long | 8 | -34.0% | **+6.1%** | 2/3 | 168 | 49% |
| dot | short | 1 | -10.7% | **-16.4%** | 0/3 | 146 | 32% |
| dot | short | 3 | -10.7% | **-15.9%** | 0/3 | 146 | 34% |
| dot | short | 5 | -10.7% | **-15.9%** | 0/3 | 141 | 36% |
| dot | short | 8 | -5.9% | **-13.1%** | 0/3 | 134 | 46% |

## Sanity check vs your TradingView chart (BTCUSDT.P, 1h, last 12 closed candles)

Open the Data Window on TradingView (BINANCE:BTCUSDT.P, 1h) and compare FSVZO on these candles. Small differences are expected if your chart uses another exchange's feed. Big ones mean the code and the chart disagree.

| Candle open (UTC) | Close | FSVZO | State |
|---|---|---|---|
| 2026-12-08 10:00 | 47,542.9 | 29.6 | neutral |
| 2026-12-08 11:00 | 47,848.8 | 32.6 | neutral |
| 2026-12-08 12:00 | 47,606.4 | 39.3 | neutral |
| 2026-12-08 13:00 | 47,610.0 | 46.6 | neutral |
| 2026-12-08 14:00 | 46,671.8 | 31.1 | neutral |
| 2026-12-08 15:00 | 46,358.3 | 11.1 | bear |
| 2026-12-08 16:00 | 46,269.0 | -6.4 | bear |
| 2026-12-08 17:00 | 46,902.0 | -21.5 | strong_bear |
| 2026-12-08 18:00 | 47,602.8 | -16.6 | neutral |
| 2026-12-08 19:00 | 47,654.4 | -8.1 | bull |
| 2026-12-08 20:00 | 47,479.6 | -0.5 | bull |
| 2026-12-08 21:00 | 47,424.0 | 5.0 | bull |

