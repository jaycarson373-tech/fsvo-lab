# REAL mainnet MM sim v2: 281,318 trades, 72.0 h, 12 markets

- Total notional $12,007,294/day; organic (not MM-vs-MM) $1,503,636/day (12.5%).
- Designated MM accounts detected: 0xfdb52e33…, 0xba1b080c… (90.5% of one-side notional).
- Trades with any fee paid: 0.54%.
- Unique accounts: 52.

## Per market, organic flow: best config in-sample (first 2/3), scored out-of-sample (last 1/3)

| market | organic $/day | best half-spread bps | size $ | cap $ | skew | IS pnl/day | OOS pnl/day | OOS vol/day | OOS $ per $1M | OOS worst dd |
|---|---|---|---|---|---|---|---|---|---|---|
| BTC-USDT | $358,622 | 30 | 50 | 100 | 0 | $2.44 | $-0.65 | $190 | $-3,419 | $-1.27 |
| ETH-USDT | $178,578 | 10 | 10 | 300 | 0 | $1.70 | $4.08 | $2,680 | $1,524 | $-1.21 |
| XAUT-USDT | $119,604 | 10 | 10 | 100 | 0 | $0.61 | $2.27 | $722 | $3,143 | $-1.88 |
| HYPE-USDT | $107,388 | 15 | 10 | 300 | 0 | $2.89 | $0.08 | $1,410 | $56 | $-2.21 |
| ZEC-USDT | $101,717 | 30 | 10 | 300 | 0 | $4.49 | $3.99 | $550 | $7,251 | $-2.75 |
| SOL-USDT | $100,838 | 5 | 10 | 300 | 0 | $3.86 | $-1.53 | $12,210 | $-125 | $-3.53 |
| LIT-USDT | $93,161 | 15 | 10 | 300 | 0 | $2.90 | $-4.72 | $6,831 | $-691 | $-15.71 |
| XMR-USDT | $92,766 | 30 | 25 | 100 | 1 | $1.02 | $-1.94 | $179 | $-10,818 | $-3.00 |
| NEAR-USDT | $90,485 | 15 | 10 | 300 | 0 | $5.96 | $-1.04 | $2,360 | $-443 | $-3.58 |
| ENA-USDT | $88,382 | 20 | 10 | 300 | 0 | $1.00 | $1.85 | $830 | $2,229 | $-3.01 |
| XRP-USDT | $86,660 | 10 | 25 | 300 | 0 | $4.36 | $2.18 | $2,625 | $830 | $-2.70 |
| BNB-USDT | $85,434 | 10 | 25 | 300 | 0 | $1.66 | $-0.56 | $1,641 | $-343 | $-2.23 |

**All markets, out-of-sample:** pnl $4.01/day on $32,227/day volume ($124 per $1M).

## Same grid, all markets pooled, all prints vs organic only (whole window)

| flow | half-spread bps | size $ | cap $ | skew | vol/day | pnl/day | $ per $1M |
|---|---|---|---|---|---|---|---|
| all prints | 2 | 25 | 300 | 1 | $588,681 | $-226.03 | $-384 |
| all prints | 3 | 25 | 300 | 1 | $436,816 | $-171.88 | $-393 |
| all prints | 5 | 25 | 300 | 1 | $246,558 | $-109.78 | $-445 |
| all prints | 10 | 25 | 300 | 1 | $72,837 | $-37.16 | $-510 |
| all prints | 15 | 25 | 300 | 1 | $27,506 | $-14.86 | $-540 |
| all prints | 20 | 25 | 300 | 1 | $12,528 | $-7.74 | $-618 |
| all prints | 30 | 25 | 300 | 1 | $3,551 | $-5.17 | $-1,455 |
| organic | 2 | 25 | 300 | 1 | $579,528 | $-224.40 | $-387 |
| organic | 3 | 25 | 300 | 1 | $430,222 | $-169.12 | $-393 |
| organic | 5 | 25 | 300 | 1 | $242,666 | $-109.20 | $-450 |
| organic | 10 | 25 | 300 | 1 | $71,629 | $-37.73 | $-527 |
| organic | 15 | 25 | 300 | 1 | $27,159 | $-14.27 | $-525 |
| organic | 20 | 25 | 300 | 1 | $12,363 | $-7.47 | $-605 |
| organic | 30 | 25 | 300 | 1 | $3,546 | $-2.55 | $-718 |
