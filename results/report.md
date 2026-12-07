# FSVO backtest (WaveTrend-style approximation of the chart oscillator)

Run 2026-12-07T11:36:38.281Z · coins BTC, ETH, SOL, HYPE, FARTCOIN, kPEPE, PUMP, DOGE · costs: 0.045% taker fee + 0.02% slippage per side, hourly funding · 1x, returns are % of position
IS = first 60% of each history (used to rank). OOS = last 40% (never used to rank): the column that matters.

## Best variant per single timeframe (ranked on IS)
| Timeframe(s) | Mode | Variant | IS trades | IS / day | OOS trades | OOS win | OOS avg/trade | OOS / day | Coins up (OOS) | Worst DD |
|---|---|---|---|---|---|---|---|---|---|---|
| 1m | short-exit | cross-z60-9/12 | 1817 | -5.27% | 1270 | 22% | -0.164% | -18.88% | 0/8 | -29.5% |
| 3m | short-exit | cross-z60-10/21 | 1765 | -4.35% | 1159 | 30% | -0.134% | -4.67% | 0/8 | -35.4% |
| 5m | short-exit | cross-z60-10/21 | 1761 | -2.69% | 1153 | 32% | -0.067% | -1.40% | 0/8 | -27.5% |
| 15m | short-exit | cross-z60-9/12 | 1814 | -0.31% | 1208 | 34% | +0.000% | +0.00% | 4/8 | -24.2% |
| 30m | short-exit | cross-z60-10/21 | 1717 | -0.58% | 1164 | 33% | +0.030% | +0.10% | 5/8 | -24.7% |
| 1h | long-exit | cross-z60-10/21 | 1762 | -0.43% | 1124 | 31% | -0.144% | -0.24% | 1/8 | -53.8% |
| 4h | long-exit | cross-z60-9/12 | 1660 | -0.04% | 1113 | 33% | +0.030% | +0.04% | 4/8 | -55.7% |

## Top single-timeframe setups (ranked on IS)
| Timeframe(s) | Mode | Variant | IS trades | IS / day | OOS trades | OOS win | OOS avg/trade | OOS / day | Coins up (OOS) | Worst DD |
|---|---|---|---|---|---|---|---|---|---|---|
| 4h | long-exit | cross-z60-9/12 | 1660 | -0.04% | 1113 | 33% | +0.030% | +0.04% | 4/8 | -55.7% |
| 4h | long-exit | cross-z60-10/21 | 1523 | -0.06% | 1037 | 30% | -0.186% | -0.07% | 3/8 | -70.1% |
| 4h | long-exit | cross-10/21 | 1631 | -0.07% | 1088 | 31% | -0.122% | -0.04% | 3/8 | -66.6% |
| 4h | long-exit | slope-z60-10/21 | 2069 | -0.09% | 1373 | 29% | -0.083% | -0.04% | 3/8 | -70.8% |
| 4h | long-exit | cross-9/12 | 1886 | -0.09% | 1221 | 32% | +0.037% | +0.04% | 4/8 | -58.9% |
| 4h | long-exit | slope-z60-9/12 | 2227 | -0.09% | 1466 | 33% | -0.132% | -0.07% | 2/8 | -68.0% |
| 4h | long-exit | slope-10/21 | 2238 | -0.11% | 1462 | 29% | -0.030% | -0.01% | 3/8 | -62.6% |
| 4h | short-exit | cross-z60-9/12 | 1658 | -0.12% | 1106 | 39% | +0.185% | +0.09% | 6/8 | -55.8% |
| 4h | short-exit | cross-z60-10/21 | 1522 | -0.13% | 1035 | 35% | -0.006% | -0.01% | 5/8 | -67.4% |
| 4h | short-exit | cross-10/21 | 1630 | -0.14% | 1086 | 36% | +0.049% | +0.01% | 6/8 | -66.6% |
| 4h | short-exit | slope-z60-10/21 | 2067 | -0.15% | 1370 | 36% | +0.044% | +0.01% | 5/8 | -70.7% |
| 4h | flip | cross-z60-9/12 | 3318 | -0.16% | 2219 | 36% | +0.107% | +0.12% | 5/8 | -76.0% |
| 4h | short-exit | cross-9/12 | 1884 | -0.16% | 1215 | 38% | +0.170% | +0.08% | 7/8 | -60.5% |
| 4h | short-exit | slope-z60-9/12 | 2229 | -0.17% | 1459 | 37% | -0.009% | -0.02% | 4/8 | -82.6% |
| 4h | short-exit | slope-10/21 | 2236 | -0.17% | 1459 | 36% | +0.088% | +0.04% | 6/8 | -68.2% |

## Top confluence setups (ranked on IS)
| Timeframe(s) | Mode | Variant | IS trades | IS / day | OOS trades | OOS win | OOS avg/trade | OOS / day | Coins up (OOS) | Worst DD |
|---|---|---|---|---|---|---|---|---|---|---|
| 1m+5m+15m (all) | short-exit | cross-10/21 | 95 | +4.33% | 80 | 21% | -0.775% | -5.62% | 0/8 | -11.5% |
| 1m+5m+15m (all) | short-exit | cross-z60-10/21 | 86 | +4.11% | 71 | 24% | -0.976% | -6.28% | 0/8 | -19.4% |
| 1m+3m+5m (all) | short-exit | cross-9/12 | 366 | +3.56% | 250 | 26% | -0.272% | -6.15% | 0/8 | -16.6% |
| 1m+5m+15m (all) | short-exit | slope-9/12 | 162 | +3.48% | 114 | 22% | -0.576% | -5.93% | 0/8 | -18.1% |
| 1m+5m+15m (all) | short-exit | slope-10/21 | 143 | +3.10% | 104 | 19% | -0.605% | -5.70% | 0/8 | -14.6% |
| 1m+5m+15m (all) | short-exit | cross-9/12 | 119 | +2.96% | 84 | 25% | -0.710% | -5.39% | 0/8 | -12.6% |
| 1m+3m+5m (all) | short-exit | cross-10/21 | 347 | +2.79% | 223 | 23% | -0.265% | -5.35% | 0/8 | -17.0% |
| 1m+3m+5m (all) | short-exit | cross-z60-10/21 | 333 | +2.78% | 214 | 23% | -0.291% | -5.64% | 0/8 | -20.2% |
| 1m+5m+15m (all) | short-exit | slope-z60-10/21 | 121 | +2.74% | 90 | 21% | -0.762% | -6.21% | 0/8 | -21.1% |
| 1m+3m+5m (all) | short-exit | slope-10/21 | 458 | +2.38% | 331 | 20% | -0.251% | -7.54% | 0/8 | -17.9% |
| 1m+3m+5m (all) | short-exit | cross-z60-9/12 | 301 | +2.28% | 202 | 30% | -0.309% | -5.64% | 1/8 | -19.2% |
| 1m+5m+15m (all) | short-exit | cross-z60-9/12 | 86 | +2.16% | 67 | 30% | -0.987% | -5.98% | 0/8 | -21.3% |
| 1m+3m+5m (all) | short-exit | slope-z60-10/21 | 435 | +2.10% | 312 | 20% | -0.284% | -8.02% | 0/8 | -21.2% |
| 1m+5m+15m (all) | short-exit | slope-z60-9/12 | 119 | +1.45% | 91 | 25% | -0.728% | -5.99% | 0/8 | -21.8% |
| 3m+30m+4h (all) | flip | slope-9/12 | 50 | +0.54% | 36 | 53% | +4.100% | +4.45% | 6/8 | -13.5% |

## Setups profitable in BOTH halves and on ≥60% of coins out of sample
| Timeframe(s) | Mode | Variant | IS trades | IS / day | OOS trades | OOS win | OOS avg/trade | OOS / day | Coins up (OOS) | Worst DD |
|---|---|---|---|---|---|---|---|---|---|---|
| 3m+30m+4h (all) | flip | cross-9/12 | 46 | +0.04% | 28 | 64% | +6.639% | +5.60% | 7/8 | -12.7% |
| 3m+30m+4h (all) | flip | slope-9/12 | 50 | +0.54% | 36 | 53% | +4.100% | +4.45% | 6/8 | -13.5% |
| 3m+15m+1h (all) | short-exit | cross-9/12 | 84 | +0.44% | 59 | 46% | +1.592% | +2.83% | 7/8 | -10.7% |
| 5m+15m+1h (all) | flip | cross-9/12 | 262 | +0.02% | 181 | 41% | +0.805% | +2.64% | 6/8 | -21.7% |
| 3m+15m+1h (all) | short-exit | cross-z60-10/21 | 75 | +0.32% | 40 | 48% | +1.895% | +2.29% | 7/8 | -6.7% |
| 5m+15m+1h (all) | short-exit | cross-9/12 | 132 | +0.05% | 93 | 45% | +1.175% | +1.98% | 7/8 | -9.7% |
| 3m+15m+1h (all) | short-exit | cross-10/21 | 78 | +0.44% | 52 | 42% | +1.248% | +1.96% | 7/8 | -9.1% |
| 5m+1h (all) | short-exit | cross-z60-10/21 | 140 | +0.03% | 84 | 48% | +1.207% | +1.84% | 7/8 | -9.8% |
| 5m+15m+1h (all) | short-exit | cross-z60-10/21 | 112 | +0.01% | 75 | 45% | +1.225% | +1.67% | 7/8 | -10.1% |
| 3m+15m+1h (all) | short-exit | slope-9/12 | 128 | +0.18% | 83 | 40% | +0.596% | +1.49% | 6/8 | -13.5% |
| 3m+15m+1h (all) | short-exit | cross-z60-9/12 | 70 | +0.45% | 40 | 50% | +1.175% | +1.42% | 5/8 | -18.6% |
| 5m+1h (all) | short-exit | cross-z60-9/12 | 150 | +0.13% | 96 | 42% | +0.759% | +1.32% | 6/8 | -7.2% |
| 5m+1h (all) | flip | cross-z60-9/12 | 300 | +0.14% | 188 | 41% | +0.377% | +1.28% | 6/8 | -35.2% |
| 15m+1h+4h (all) | short-exit | cross-9/12 | 119 | +0.06% | 58 | 48% | +3.095% | +1.08% | 8/8 | -12.6% |
| 5m+15m+1h (all) | short-exit | cross-z60-9/12 | 105 | +0.24% | 69 | 42% | +0.790% | +0.99% | 5/8 | -20.0% |

Variant key: slope = green while the FSVO line rises; cross = line above its 4-bar average; z60 = no longs above +60 / no shorts below -60; n1/n2 = oscillator lengths.