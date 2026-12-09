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

## Python lab (`lab/`): the real FSVZO from perpbot

`lab/fsvzo.py` is copied unchanged from perpbot (which carried it over unchanged from the FSVO repo), so these tests use that indicator code instead of the TypeScript stand-in.

- `lab/data.py`: downloads 1m candles for Binance USD-M perps from Binance's free public archive (data.binance.vision) into `data/` (git-ignored).
- `lab/engine.py`: resampling to 3m/5m/15m/1h/4h, no-look-ahead alignment of higher timeframes, fills at the next open, 0.045% fee + 0.02% slippage per side, stops/takes, minimum hold, leverage with liquidation check.
- `lab/run.py`: the grid. Six timeframe stacks × entry rules (flip, 1 higher TF, cascade, confirmed cascade, strong cascade, pullback, fade) × exits × sides, plus a false-entry study, a minimum-hold study and a leverage table. The first 2/3 of the data ranks strategies, the last 1/3 is the out-of-sample check. Writes `results/lab_report.md` and `results/lab_all.csv`.

```bash
pip install numpy pandas
python3 -m lab.data BTC ETH SOL --months 12
python3 -m lab.run BTC ETH SOL
python3 tests/py/test_lab.py
```

Before trusting results, compare the sanity-check table at the bottom of the report with TradingView's Data Window.
