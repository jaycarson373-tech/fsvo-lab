# Chart rules from the Dec 9 Bybit 5m / 30m screenshots

12 months of BTC/ETH/SOL 1m data, simulated on 1m candles, higher timeframes only once closed. OOS = last third, never used to pick.

## R1-R3 with fees (lab/confluence.py)

```
OOS = after the 2/3 cut (never used to pick). Returns compound full equity at 1x after fees.
rule side  exit on      min hold |   IS ret |  OOS ret   up  trades  /day  win      avg
R1   both  5m dot              1 |  -100.0% |   -99.7% 0/3   12646  33.9  19%  -0.134%
R1   both  5m dot             15 |  -100.0% |   -99.3% 0/3   11106  29.8  21%  -0.132%
R1   both  15m dot             1 |   -99.8% |   -95.5% 0/3    7131  19.1  24%  -0.129%
R1   both  15m dot            15 |   -99.7% |   -95.2% 0/3    7019  18.8  25%  -0.129%
R1   long  5m dot              1 |   -99.6% |   -94.1% 0/3    6346  17.0  18%  -0.133%
R1   long  5m dot             15 |   -99.4% |   -92.4% 0/3    5861  15.7  21%  -0.131%
R1   long  15m dot             1 |   -95.6% |   -79.5% 0/3    3551   9.5  24%  -0.133%
R1   long  15m dot            15 |   -95.5% |   -79.6% 0/3    3551   9.5  24%  -0.133%
R1   short 5m dot              1 |   -99.5% |   -94.1% 0/3    6300  16.9  20%  -0.134%
R1   short 5m dot             15 |   -99.2% |   -92.6% 0/3    5807  15.6  22%  -0.134%
R1   short 15m dot             1 |   -94.6% |   -78.1% 0/3    3580   9.6  25%  -0.126%
R1   short 15m dot            15 |   -94.7% |   -78.1% 0/3    3580   9.6  26%  -0.126%
R2   both  3m dot              1 |  -100.0% |  -100.0% 0/3   17781  47.7  15%  -0.137%
R2   both  3m dot             15 |  -100.0% |   -99.9% 0/3   14485  38.8  21%  -0.139%
R2   both  5m dot              1 |  -100.0% |   -99.9% 0/3   14321  38.4  18%  -0.136%
R2   both  5m dot             15 |  -100.0% |   -99.7% 0/3   13104  35.1  21%  -0.136%
R2   both  15m dot             1 |   -99.9% |   -97.3% 0/3    8007  21.5  26%  -0.133%
R2   both  15m dot            15 |   -99.9% |   -97.1% 0/3    7935  21.3  26%  -0.132%
R2   long  3m dot              1 |  -100.0% |   -98.2% 0/3    8906  23.9  15%  -0.135%
R2   long  3m dot             15 |   -99.9% |   -96.8% 0/3    7494  20.1  20%  -0.137%
R2   long  5m dot              1 |   -99.8% |   -96.0% 0/3    7144  19.2  18%  -0.135%
R2   long  5m dot             15 |   -99.7% |   -94.9% 0/3    6713  18.0  21%  -0.133%
R2   long  15m dot             1 |   -97.1% |   -83.8% 0/3    3999  10.7  25%  -0.135%
R2   long  15m dot            15 |   -97.1% |   -83.9% 0/3    3999  10.7  26%  -0.135%
R2   short 3m dot              1 |  -100.0% |   -98.4% 0/3    8875  23.8  15%  -0.139%
R2   short 3m dot             15 |   -99.8% |   -97.1% 0/3    7474  20.0  22%  -0.141%
R2   short 5m dot              1 |   -99.8% |   -96.4% 0/3    7177  19.2  18%  -0.138%
R2   short 5m dot             15 |   -99.7% |   -95.7% 0/3    6717  18.0  22%  -0.139%
R2   short 15m dot             1 |   -96.2% |   -83.1% 0/3    4008  10.7  26%  -0.131%
R2   short 15m dot            15 |   -96.2% |   -82.9% 0/3    4008  10.7  26%  -0.130%
R3   both  3m dot              1 |   -89.0% |   -66.2% 0/3    2327   6.2  18%  -0.140%
R3   both  3m dot             15 |   -85.5% |   -60.9% 0/3    1976   5.3  23%  -0.142%
R3   both  5m dot              1 |   -84.8% |   -60.3% 0/3    1964   5.3  20%  -0.141%
R3   both  5m dot             15 |   -82.9% |   -58.8% 0/3    1873   5.0  23%  -0.141%
R3   both  15m dot             1 |   -75.4% |   -52.0% 0/3    1534   4.1  31%  -0.142%
R3   both  15m dot            15 |   -75.5% |   -52.2% 0/3    1534   4.1  31%  -0.142%
R3   long  3m dot              1 |   -69.7% |   -43.1% 0/3    1247   3.3  19%  -0.135%
R3   long  3m dot             15 |   -64.8% |   -39.8% 0/3    1066   2.9  24%  -0.142%
R3   long  5m dot              1 |   -63.1% |   -38.6% 0/3    1048   2.8  22%  -0.139%
R3   long  5m dot             15 |   -60.4% |   -37.8% 0/3    1007   2.7  24%  -0.141%
R3   long  15m dot             1 |   -47.4% |   -35.0% 0/3     817   2.2  32%  -0.156%
R3   long  15m dot            15 |   -47.6% |   -34.9% 0/3     817   2.2  32%  -0.155%
R3   short 3m dot              1 |   -63.6% |   -40.5% 0/3    1080   2.9  16%  -0.145%
R3   short 3m dot             15 |   -58.8% |   -35.1% 0/3     910   2.4  22%  -0.142%
R3   short 5m dot              1 |   -58.9% |   -35.3% 0/3     916   2.5  19%  -0.142%
R3   short 5m dot             15 |   -57.0% |   -33.7% 0/3     866   2.3  22%  -0.142%
R3   short 15m dot             1 |   -53.0% |   -26.1% 0/3     717   1.9  29%  -0.125%
R3   short 15m dot            15 |   -53.0% |   -26.4% 0/3     717   1.9  29%  -0.127%
```

## 30m rules and gross edge (lab/tf30.py)

```
=== WITH FEES (0.045% + 0.02% slippage per side) ===
costs per side: fee 0.045% + slippage 0.020%
rule |  OOS ret   up  trades  /day  win  avg/trade |   IS ret
R4   |   -87.8% 0/3    4561  12.2  29%   -0.1357% |   -96.9%
R5   |   -99.8% 0/3   13581  36.4  19%   -0.1355% |  -100.0%
R1   |   -99.7% 0/3   12646  33.9  19%   -0.1337% |  -100.0%
R3   |   -52.0% 0/3    1534   4.1  31%   -0.1417% |   -75.4%

=== NO FEES, NO SLIPPAGE ===
costs per side: fee 0.000% + slippage 0.000%
rule |  OOS ret   up  trades  /day  win  avg/trade |   IS ret
R4   |   -12.2% 1/3    4561  12.2  41%   -0.0057% |   +68.0%
R5   |   -24.2% 0/3   13581  36.4  39%   -0.0055% |    -9.6%
R1   |   -16.4% 0/3   12646  33.9  39%   -0.0037% |    -7.9%
R3   |    -6.6% 0/3    1534   4.1  43%   -0.0117% |    -6.1%
```

Average result per trade is about -0.13% with costs and about 0.00% without: the dot rules have no directional edge on these timeframes, so fees decide the outcome.
