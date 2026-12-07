# Funding God: the desk app (spec)

One local app that runs Jay's whole perp-DEX operation: every wallet and venue account, funding-rate arbitrage, FSVO strategies, points and competitions, bug bounties, and a breakdown of exactly where every dollar came from, in the style of the "BREAKDOWN" tracker givenoxbt posts on X. It also turns each day's numbers into draft X posts.

Runs on Jay's PC first (localhost). Testnet and paper until Jay says go. Nothing here signs a mainnet transaction without an explicit go from Jay.

## Who uses it and how

- Jay opens the dashboard each morning and sees: yesterday's and this month's PnL by source, what's open, what each of the 100 accounts did, funding earned, points earned, and what needs a click (logins, approvals, claims).
- Bots trade through API/agent keys. Browsers are only for logins, key creation and things with no API.
- Claude (in Claude Code with Chrome) is the operator: it reads Discord/X/venue pages, runs bug tests, and drafts posts. It never posts or approves wallet popups itself.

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
9. **Settings**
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
4. **Testnet execution** through agent keys on venues that have testnets (REAL, Pacifica, TxFlow, RISEx, Variational). Bug-hunt logging built in: every order logs sent / expected / actual.
5. **Live, small.** Only for strategies with positive results after fees over 100+ paper/testnet trades, only after Jay's explicit go, with caps.

## Open questions for Jay

- Exact venue list and which have API/agent keys (Claude researches this first; results in docs/APIS.md).
- The FSVO Pine source (TradingView: indicator settings → {} icon), or its name.
- Does Jay have a TradingView plan with webhooks?
- oragami.tech: what it is and its points system (check in Jay's browser).
