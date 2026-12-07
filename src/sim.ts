// Turns signal streams into trades with every cost: taker fee and slippage on each side, and hourly funding while a
// position is open (longs pay positive funding). A signal is acted on at its candle's close (t + interval), at that
// close price plus slippage: you only know the candle's color once it has closed.
import { MS, type Funding, type Interval } from "./hl";
import type { Signal, State } from "./fsvo";

export type Mode = "flip" | "long-exit" | "short-exit" | "flat-on-neutral";
export const MODES: Mode[] = ["flip", "long-exit", "short-exit", "flat-on-neutral"];
export type Costs = { feeBps: number; slipBps: number };
export const HL_COSTS: Costs = { feeBps: 4.5, slipBps: 2 };

/** What position a state asks for under a mode; null = keep whatever is open. */
export function desired(mode: Mode, s: State, cur: State): State | null {
  if (mode === "flip") return s === 0 ? null : s;
  if (mode === "flat-on-neutral") return s;
  if (mode === "long-exit") return s === 1 ? 1 : s === -1 ? 0 : null;
  void cur;
  return s === -1 ? -1 : s === 1 ? 0 : null;                          // short-exit
}

export type Trade = { side: 1 | -1; entryT: number; exitT: number; entry: number; exit: number; ret: number; funding: number };
export type Result = { trades: number; winRate: number; avgRet: number; totalRet: number; compounded: number; maxDD: number; exposure: number; avgHoldMin: number; list: Trade[] };

/** Decision points: time the state is known, price at that time, and the state. */
export type Step = { t: number; price: number; state: State };

const cumCache = new WeakMap<Funding[], { upTo: (t: number) => number }>();
/** Prefix sums of funding so "funding paid between a and b" is two binary searches. */
export function cumulative(f: Funding[]) {
  const hit = cumCache.get(f);
  if (hit) return hit;
  const ts = f.map((x) => x.t), sums: number[] = [];
  f.forEach((x, i) => sums.push((i ? sums[i - 1] : 0) + x.rate));
  const upTo = (t: number) => {                                              // sum of rates with time <= t
    let lo = 0, hi = ts.length - 1, ans = -1;
    while (lo <= hi) { const m = (lo + hi) >> 1; if (ts[m] <= t) { ans = m; lo = m + 1; } else hi = m - 1; }
    return ans < 0 ? 0 : sums[ans];
  };
  const v = { upTo };
  cumCache.set(f, v);
  return v;
}

export function simulate(steps: Step[], f: Funding[], mode: Mode, costs: Costs = HL_COSTS): Result {
  const cost = (costs.feeBps + costs.slipBps) / 10_000;
  const list: Trade[] = [];
  let pos: State = 0, entry = 0, entryT = 0;
  const cum = cumulative(f);
  const fundingBetween = (a: number, b: number, side: number) => -side * (cum.upTo(b) - cum.upTo(a));   // what the position earns (negative = paid)
  const close = (t: number, price: number) => {
    if (pos === 0) return;
    const side = pos as 1 | -1;
    const gross = side * (price / entry - 1);
    const fund = fundingBetween(entryT, t, side);
    list.push({ side, entryT, exitT: t, entry, exit: price, ret: gross - 2 * cost + fund, funding: fund });
    pos = 0;
  };
  for (const s of steps) {
    const want = desired(mode, s.state, pos);
    if (want === null || want === pos) continue;
    close(s.t, s.price);
    if (want !== 0) { pos = want; entry = s.price; entryT = s.t; }
  }
  if (steps.length) close(steps[steps.length - 1].t, steps[steps.length - 1].price);
  return score(list, steps.length ? steps[steps.length - 1].t - steps[0].t : 0);
}

export function score(list: Trade[], spanMs: number): Result {
  let eq = 1, peak = 1, maxDD = 0, held = 0;
  for (const t of list) { eq *= 1 + t.ret; peak = Math.max(peak, eq); maxDD = Math.max(maxDD, 1 - eq / peak); held += t.exitT - t.entryT; }
  const wins = list.filter((t) => t.ret > 0).length;
  return { trades: list.length, winRate: list.length ? wins / list.length : 0, avgRet: list.length ? list.reduce((s, t) => s + t.ret, 0) / list.length : 0,
    totalRet: list.reduce((s, t) => s + t.ret, 0), compounded: eq - 1, maxDD, exposure: spanMs ? held / spanMs : 0, avgHoldMin: list.length ? held / list.length / 60e3 : 0, list };
}

/** Single timeframe: act at each candle close. */
export const stepsFor = (sig: Signal[], interval: Interval): Step[] => sig.map((s) => ({ t: s.t + MS[interval], price: s.close, state: s.state }));

/**
 * Confluence: on the fastest timeframe's closes, combine each timeframe's latest closed state.
 * "all" = every timeframe agrees (else neutral); "majority" = more agree one way than the other.
 */
export function confluence(streams: { interval: Interval; sig: Signal[] }[], rule: "all" | "majority"): Step[] {
  const sorted = [...streams].sort((a, b) => MS[a.interval] - MS[b.interval]);
  const fast = sorted[0];
  const idx = sorted.map(() => -1);
  const out: Step[] = [];
  for (const s of fast.sig) {
    const t = s.t + MS[fast.interval];
    const states: State[] = sorted.map((st, k) => {
      while (idx[k] + 1 < st.sig.length && st.sig[idx[k] + 1].t + MS[st.interval] <= t) idx[k]++;
      return idx[k] >= 0 ? st.sig[idx[k]].state : 0;
    });
    const up = states.filter((x) => x === 1).length, down = states.filter((x) => x === -1).length;
    const state: State = rule === "all" ? (up === states.length ? 1 : down === states.length ? -1 : 0) : up > down ? 1 : down > up ? -1 : 0;
    out.push({ t, price: s.close, state });
  }
  return out;
}
