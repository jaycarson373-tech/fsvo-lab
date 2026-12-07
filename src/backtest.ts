// The FSVO grid: every timeframe on its own, every mode, a set of FSVO variants, across several perps, then
// multi-timeframe confluence. Each run is split in time: the first 60% picks the winners, the last 40% (never seen
// while picking) shows whether they hold up. Writes results/report.md and results/report.json.
//   npm run backtest -- [coins=BTC,ETH,SOL,HYPE,FARTCOIN,kPEPE,PUMP,DOGE]
import { mkdirSync, writeFileSync } from "node:fs";
import { candles, funding, MS, type Interval } from "./hl";
import { DEFAULT_OSC, oscSignals, type OscConfig, type Signal } from "./fsvo";
import { confluence, MODES, simulate, stepsFor, type Mode, type Result, type Step } from "./sim";

const COINS = (process.argv[2] ?? "BTC,ETH,SOL,HYPE,FARTCOIN,kPEPE,PUMP,DOGE").split(",");
const INTERVALS: Interval[] = ["1m", "3m", "5m", "15m", "30m", "1h", "4h"];
const VARIANTS: Record<string, OscConfig> = {};
for (const signal of ["slope", "cross"] as const) for (const zone of [null, 60]) for (const [n1, n2] of [[10, 21], [9, 12]] as const)
  VARIANTS[`${signal}${zone ? "-z" + zone : ""}-${n1}/${n2}`] = { ...DEFAULT_OSC, signal, zone, n1, n2 };
const CONFLUENCE: Interval[][] = [["1m", "5m", "15m"], ["3m", "15m", "1h"], ["5m", "15m", "1h"], ["5m", "1h"], ["15m", "1h", "4h"], ["3m", "30m", "4h"], ["1m", "3m", "5m"]];
const DATA = "data";

type Row = { key: string; kind: "single" | "confluence"; tf: string; mode: Mode; variant: string; rule?: string;
  is: Agg; oos: Agg };
type Agg = { trades: number; winRate: number; avgRet: number; perDay: number; maxDD: number; coinsUp: number; coins: number };

const split = (steps: Step[]) => { const cut = Math.floor(steps.length * 0.6); return [steps.slice(0, cut), steps.slice(cut)] as const; };
function agg(rs: { r: Result; days: number }[]): Agg {
  const trades = rs.reduce((s, x) => s + x.r.trades, 0);
  const wins = rs.reduce((s, x) => s + x.r.winRate * x.r.trades, 0);
  return { trades, winRate: trades ? wins / trades : 0, avgRet: trades ? rs.reduce((s, x) => s + x.r.totalRet, 0) / trades : 0,
    perDay: rs.reduce((s, x) => s + (x.days ? x.r.totalRet / x.days : 0), 0) / rs.length, maxDD: Math.max(0, ...rs.map((x) => x.r.maxDD)),
    coinsUp: rs.filter((x) => x.r.totalRet > 0).length, coins: rs.length };
}
const days = (s: Step[]) => (s.length > 1 ? (s[s.length - 1].t - s[0].t) / 86400e3 : 0);

async function main() {
  const data: Record<string, { c: Record<string, Awaited<ReturnType<typeof candles>>>; f: Awaited<ReturnType<typeof funding>> }> = {};
  for (const coin of COINS) {
    const c: Record<string, Awaited<ReturnType<typeof candles>>> = {};
    for (const iv of INTERVALS) c[iv] = await candles(coin, iv, { dir: DATA });
    const start = Math.min(...Object.values(c).map((x) => x[0]?.t ?? Date.now()));
    data[coin] = { c, f: await funding(coin, start, { dir: DATA }) };
    process.stderr.write(`loaded ${coin}: ${INTERVALS.map((iv) => `${iv} ${c[iv].length}`).join(", ")}, funding ${data[coin].f.length}\n`);
  }

  const rows: Row[] = [];
  const sigCache = new Map<string, Signal[]>();
  const sig = (coin: string, iv: Interval, v: string) => {
    const k = `${coin}|${iv}|${v}`;
    if (!sigCache.has(k)) sigCache.set(k, oscSignals(data[coin].c[iv], VARIANTS[v]));
    return sigCache.get(k)!;
  };
  for (const iv of INTERVALS) for (const v of Object.keys(VARIANTS)) for (const mode of MODES) {
    const is: { r: Result; days: number }[] = [], oos: { r: Result; days: number }[] = [];
    for (const coin of COINS) {
      const [a, b] = split(stepsFor(sig(coin, iv, v), iv));
      is.push({ r: simulate(a, data[coin].f, mode), days: days(a) }); oos.push({ r: simulate(b, data[coin].f, mode), days: days(b) });
    }
    rows.push({ key: `${iv} ${mode} ${v}`, kind: "single", tf: iv, mode, variant: v, is: agg(is), oos: agg(oos) });
  }
  for (const set of CONFLUENCE) for (const rule of ["all", "majority"] as const) for (const v of Object.keys(VARIANTS)) for (const mode of MODES) {
    const is: { r: Result; days: number }[] = [], oos: { r: Result; days: number }[] = [];
    for (const coin of COINS) {
      const steps = confluence(set.map((iv) => ({ interval: iv, sig: sig(coin, iv, v) })), rule);
      const [a, b] = split(steps);
      is.push({ r: simulate(a, data[coin].f, mode), days: days(a) }); oos.push({ r: simulate(b, data[coin].f, mode), days: days(b) });
    }
    rows.push({ key: `${set.join("+")} ${rule} ${mode} ${v}`, kind: "confluence", tf: set.join("+"), mode, variant: v, rule, is: agg(is), oos: agg(oos) });
  }

  const pct = (x: number, d = 2) => `${x >= 0 ? "+" : ""}${(x * 100).toFixed(d)}%`;
  const line = (r: Row) => `| ${r.tf}${r.rule ? ` (${r.rule})` : ""} | ${r.mode} | ${r.variant} | ${r.is.trades} | ${pct(r.is.perDay)} | ${r.oos.trades} | ${(r.oos.winRate * 100).toFixed(0)}% | ${pct(r.oos.avgRet, 3)} | ${pct(r.oos.perDay)} | ${r.oos.coinsUp}/${r.oos.coins} | ${pct(-r.oos.maxDD, 1)} |`;
  const head = "| Timeframe(s) | Mode | Variant | IS trades | IS / day | OOS trades | OOS win | OOS avg/trade | OOS / day | Coins up (OOS) | Worst DD |\n|---|---|---|---|---|---|---|---|---|---|---|";
  const enough = (r: Row) => r.is.trades >= 30 && r.oos.trades >= 20;
  const pick = (kind: Row["kind"]) => rows.filter((r) => r.kind === kind && enough(r)).sort((a, b) => b.is.perDay - a.is.perDay).slice(0, 15);
  const bestPerTf = INTERVALS.map((iv) => rows.filter((r) => r.kind === "single" && r.tf === iv && enough(r)).sort((a, b) => b.is.perDay - a.is.perDay)[0]).filter(Boolean);
  const holdUp = rows.filter((r) => enough(r) && r.is.perDay > 0 && r.oos.perDay > 0 && r.oos.coinsUp >= Math.ceil(r.oos.coins * 0.6)).sort((a, b) => b.oos.perDay - a.oos.perDay).slice(0, 15);

  const md = [
    `# FSVO backtest (WaveTrend-style approximation of the chart oscillator)`, ``, `Run ${new Date().toISOString()} · coins ${COINS.join(", ")} · costs: 0.045% taker fee + 0.02% slippage per side, hourly funding · 1x, returns are % of position`,
    `IS = first 60% of each history (used to rank). OOS = last 40% (never used to rank): the column that matters.`, ``,
    `## Best variant per single timeframe (ranked on IS)`, head, ...bestPerTf.map(line), ``,
    `## Top single-timeframe setups (ranked on IS)`, head, ...pick("single").map(line), ``,
    `## Top confluence setups (ranked on IS)`, head, ...pick("confluence").map(line), ``,
    `## Setups profitable in BOTH halves and on ≥60% of coins out of sample`, holdUp.length ? head : "_None._", ...holdUp.map(line), ``,
    `Variant key: slope = green while the FSVO line rises; cross = line above its 4-bar average; z60 = no longs above +60 / no shorts below -60; n1/n2 = oscillator lengths.`,
  ].join("\n");
  mkdirSync("results", { recursive: true });
  writeFileSync("results/report.md", md);
  writeFileSync("results/report.json", JSON.stringify(rows, null, 1));
  console.log(md);
}
main().catch((e) => { console.error(e); process.exit(1); });
