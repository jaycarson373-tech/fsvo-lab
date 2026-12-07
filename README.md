# fsvo-lab

Backtests and forward-tests "FSVO" signals on Hyperliquid perps, one timeframe at a time and as multi-timeframe confluence. Every result is after fees, slippage and funding.

- `src/fsvo.ts`: FSVO as a WaveTrend-style oscillator. The line is green while rising and red while falling, with ±60 zones. This approximates the chart indicator until its Pine source is plugged in. An older vote-based version (funding / trend / volume / OI) is still there for comparison.
- `src/sim.ts`: turns signals into trades.
  - Modes: `flip` (green → long, red → short), `long-exit` (green → long, red → flat), `short-exit` (the mirror), `flat-on-neutral`.
  - Costs: 0.045% taker fee plus 0.02% slippage per side, and hourly funding while a position is open.
  - Confluence on the fastest timeframe uses only closed higher-timeframe candles.
- `src/backtest.ts`: the grid. Timeframes 1m–4h × modes × variants × coins, plus confluence sets. The first 60% of each history ranks the setups; the last 40% is the honest out-of-sample check. Writes `results/report.md`.

```bash
npm install
npm test
npm run backtest            # or: npm run backtest -- BTC,ETH,SOL
```
