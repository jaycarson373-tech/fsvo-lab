# Funding God: the desk app (spec)

One local app that runs Jay's whole perp-DEX operation: every wallet and venue account, funding-rate arbitrage, FSVO strategies, points and competitions, bug bounties, and a breakdown of exactly where every dollar came from, in the style of the "BREAKDOWN" tracker givenoxbt posts on X. It also turns each day's numbers into draft X posts.

Runs on Jay's PC first (localhost). Testnet and paper until Jay says go. Nothing here signs a mainnet transaction without an explicit go from Jay.

## Who uses it and how

- Jay opens the dashboard each morning and sees: yesterday's and this month's PnL by source, what's open, what each of the 100 accounts did, funding earned, points earned, and what needs a click (logins, approvals, claims).
- Bots trade through API/agent keys. Browsers are only for logins, key creation and things with no API.
- Claude (in Claude Code with Chrome) is the operator: it reads Discord/X/venue pages, runs bug tests, and drafts posts. It never posts or approves wallet popups itself.

## Start from what already exists (don't rebuild)

Codex already built most of the engine in Oct–Nov 2026. Build Funding God on top of it:
- **github.com/jaycarson373-tech/perpbot** (Python, Railway): funding_arb, spread_arb, market_maker (post-only, FSVZO skew, never trades against Jay's own accounts), signals (FSVZO dots per timeframe, TradingView alerts); 50-account strategy grid; daily leaderboard with P&L, volume, points, points per $1k and cost per point per account, engine and venue; weekly optimizer; one risk desk (caps, daily loss limit, kill switch). Venues: Pacifica, Imperial, Lighter, Extended, Nado, Perpl, RISEx; Variational data only. The real indicator is in `perpbot/fsvzo.py`.
- **github.com/jaycarson373-tech/suff-arb** ("Sufficient Arbitrage"): password-protected dashboard, funding research, paper strategies, points tracking, API/MCP. Plus `suff-arb-monitor` (hourly scheduler), `suff-arb-strategy-worker` (FSVZO signal bridge), `arb-points-research` (points economics), `arbidex`, `AutoArb`.
- The indicator is **FSVZO** (Fourier Smoothed Volume Zone Oscillator): Fourier low-pass on close, Volume Zone Oscillator on it, EMA smoothing, Ehlers white-noise gate; states strong_bull / bull / bear / strong_bear / overbought (≥40) / oversold (≤-40) / neutral; zones 15 / 40 / 60. This repo's `src/fsvo.ts` is a WaveTrend stand-in and must be replaced with a port of `perpbot/fsvzo.py`, then the backtests rerun.

**Decision: combine them.** suff-arb (Next.js, deployed at confluence-fsvo.vercel.app, private desk at /desk behind the owner password) becomes the front end: it already has overview, arbitrage, FSVO + Crayon confluence, alerts, rewards & farms (points ledger), competition tracker, account roster, carry receipts, paper desks, connections for 10 venues and an execution lab, plus a /api/v1 + MCP research API and a Telegram bot. perpbot (Python, Railway) becomes the engine: real (testnet first) execution on 7 venues, the 50-account grid, risk desk, daily leaderboard with cost per point and the weekly optimizer. Wire suff-arb pages to perpbot's /status JSON (read-only) and add what's missing: per-wallet PnL and strategy history, cost-per-point breakdown + optimisation score, optimiser proposals with approve/apply, market-making page, volume-boost mode with a fee budget, spread-arb page, and the Posts page.

First job: clone perpbot and suff-arb, run suff-arb's dashboard locally so Jay can see it, list what each page and engine already does against the pages below, and only build what's missing. One front end (this spec) over perpbot's engines.

## Pages

1. **Overview**
   - Month-to-date and today: total PnL, with a horizontal bar breakdown by source: Funding arb · FSVO strategies · Competitions/prizes · Points & airdrops (realised / unrealised) · Bug bounties · Referrals. Fees and funding paid shown as negatives.
   - Equity curve across all accounts. Per-venue cards: balance, open positions, today's PnL, points.
   - "Needs you" list: expiring sessions, approvals, claims, deposits to move.
2. **Accounts** (the 100-slot grid)
   - Rows = wallets W01–W10, columns = venues (REAL, Variational, Nado, TxFlow, PopDEX, Imperial, Pacifica, Proxima, RISEx, Metric, …). Cell = status (paper / testnet / live / off), balance, open positions, points, last activity, assigned strategy.
   - Import/export the Google Sheet layout (id, venue, wallet, mode, strategy, allocation, status, notes).
   - Per-account page: positions, orders, fills, funding, PnL, points history, notes.
3. **Funding** (our own arbxyz-style board)
   - Live funding rates for every coin × venue, normalised to per-hour and APR; spread between best long and best short venue; executable spread from bid/ask and slippage at the chosen size; open interest; next funding time.
   - Filters: venues, coins, min spread, min OI. Alerts (Telegram/Discord webhook) when a pair crosses a threshold.
   - Pair backtest: pick coin + long venue + short venue + dates, replay settled funding both legs minus fees, show the equity curve.
   - Open arb positions: each pair's legs, funding earned, price PnL, net, days open, close button (testnet/paper).
4. **FSVO**
   - Signal grid: coins × timeframes (1m, 3m, 5m, 15m, 30m, 1h, 4h), green/red/neutral, plus confluence sets (e.g. 3m+30m+4h all agree).
   - Strategy runners per account/slot with their own config; paper results side by side (trades, win rate, avg win/loss, expectancy after fees and funding, drawdown).
   - TradingView webhook log (FSVO alerts in), and the in-code FSVO (src/fsvo.ts, to be matched exactly once the Pine source is supplied).
5. **Points & competitions**
   - Per venue: season, points, rank, points per $ volume and per $ fees (cost per point), estimated value, airdrop status (claimed / unclaimed / unrealised value like $XTEN).
   - Competitions: entry, rank, prize, paid date.
6. **Bug bounties**
   - Submissions table: venue, title, date, severity, status, payout (e.g. REAL reduce-only bug, $500). Links to the report folders in real-bugs/.
7. **Ledger**
   - Every income and expense line with a source tag (funding, trade PnL, fee, prize, airdrop, bounty, deposit, withdrawal, gas). This is what the Overview breakdown sums. CSV export.
8. **Posts**
   - Each evening, drafts 3 X posts from the day's real numbers, plus a weekly and monthly recap with a breakdown chart image (same look as the Overview bars). Formats: "made $X today, no directional trades: funding $A, comps $B, points $C"; one-trade breakdown (pair, venues, rates, size, funding collected); tool/screenshot post; lesson-learned post. Drafts only. Jay posts.
9. **Wallet detail** (replaces the Google Sheet)
   - Per wallet (W01–W10): total PnL, PnL per venue, PnL per strategy, points per venue per week, capital deployed, fees, funding, drawdown.
   - Strategy history: which strategy and config ran on each account and when, with the result of each run, so we can see what worked where.
10. **Cost per point & optimisation**
   - Points per week per account and venue.
   - Cost per point = (fees + funding paid + slippage + trading losses − trading gains − funding earned − rebates) ÷ points. Negative means we were paid to farm. Show the breakdown of each component per account and venue.
   - Optimisation score 0–100 per account, venue and overall: cost per point vs target (≤ 0 scores highest), points per $ of capital, drawdown, and how much of the allocation is actually working.
   - **Weekly optimiser** (every Monday, or on demand): ranks every account × venue × strategy, proposes moves (shift capital, switch strategy, change sizes, pause losers) and shows the before/after projection. Applies only when Jay approves. Goal: cost per point ≤ 0 everywhere.
   - **Mode per venue:** *Profit* (target cost per point < 0) or *Volume boost* (Jay sets a weekly fee budget, e.g. $50, to push volume and OI on a venue; the app tracks the marginal cost of each extra point and stops at the budget).
11. **Spread arb**
   - Same coin, different venues: executable price spread from bid/ask after both sides' fees and slippage at size; alerts; paper/testnet execution; history of captured spreads.
12. **Market making tool**
   - Quote both sides around mid on chosen venues and markets: spread, size, levels, inventory limit, cancel/replace cadence, post-only, maker-rebate capture (REAL testnet shows a −0.005% maker rebate).
   - Skew quotes with signals: FSVO and Crayons multi-timeframe confluence lean the quotes toward the trend and pull the side that's against it.
   - **Self-trade prevention across ALL of Jay's accounts is mandatory:** a quote from one account must never be able to match an order from another of Jay's accounts (venues don't allow self-trading). Check every quote against all open orders of every account before sending.
   - Shows PnL split into spread captured, rebates, inventory PnL and fees, plus volume, maker share and points earned.
13. **Signals lab (FSVO + Crayons)**
   - Implement both indicators exactly from their Pine sources, then study them across 1m–4h: how often each timeframe flips, how long each state lasts, forward returns after each state and combination.
   - Find confluence rules that are profitable after costs (directional), and which signal states make market-making quotes safest (skew/pause rules). Out-of-sample checks only.
14. **Settings**
   - API/agent keys per account: entered once, stored encrypted on disk, never shown again, never logged, never committed. Withdraw-capable keys refused.
   - Risk: max size per account, max open positions, daily loss cap per account and global, global kill switch (on every page).

## How it's built

- Next.js (App Router) + Tailwind for the UI; a Node/TypeScript worker for connectors and bots; SQLite (better-sqlite3) locally, Supabase later if it moves to a server.
- Connectors, one module per venue, same interface: markets, funding (current + history), order book top, account (balances/positions/orders/fills/funding) by address or API key, and for trading venues place/cancel through agent keys.
  - Read-only first: public funding/markets for every venue that exposes them (start with Hyperliquid, Pacifica, TxFlow, Variational, PopDEX, RISEx, REAL testnet indexer).
  - Trading second, testnet first, only venues with agent/API keys that can't withdraw.
- Every order writes an audit row (idempotency key) before it's sent. Reconcile on boot.
- Reuse what exists: src/hl.ts, src/fsvo.ts, src/sim.ts in this repo; the paper engine in github.com/jaycarson373-tech/wick (src/paper.ts); the REAL indexer scripts in trading/real-liq-hunt.

## Phases (one at a time, show Jay each before moving on)

1. **Tracker, read-only.** Accounts grid from the sheet, manual ledger entries, Overview breakdown, public funding board for 3+ venues. No keys.
2. **Funding board + backtest** across all venues with public data; alerts.
3. **Paper trading.** FSVO runners and funding-arb pairs on paper with live data; results on the FSVO and Funding pages.
4. **Signals lab + market making on paper.** FSVO/Crayons study, MM tool on paper with live books, optimiser running weekly on paper results.
5. **Testnet execution** through agent keys on venues that have testnets (REAL, Pacifica, TxFlow, RISEx, Variational). Bug-hunt logging built in: every order logs sent / expected / actual.
6. **Live, small.** Only for strategies with positive results after fees over 100+ paper/testnet trades, only after Jay's explicit go, with caps.

## Open questions for Jay

- Exact venue list and which have API/agent keys (Claude researches this first; results in docs/APIS.md).
- "Crayons" is the Crayon indicator suff-arb already pairs with FSVO on /desk/confluence; still need its Pine source, and the FSVZO Pine source (to confirm perpbot's port matches TradingView) (TradingView: indicator settings → {} icon), or their exact names and authors.
- Does Jay have a TradingView plan with webhooks?
- oragami.tech: what it is and its points system (check in Jay's browser).
- Study @givenoxbt and @cryppimagic on X (in Jay's logged-in Chrome): what they track, how they break down income (funding arb, comps, points, airdrops), their tools and post formats. Fold the useful ideas into the Overview, Ledger and Posts pages.
