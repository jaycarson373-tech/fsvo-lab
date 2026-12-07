// FSVO v0: a per-candle green / red / neutral state built from votes, one per ingredient. All thresholds live in the
// config so variants are just different configs.
//   F  Funding (contrarian): funding far above zero means crowded longs → bearish vote; far below → bullish vote.
//   S  Structure / trend: close above its EMA → bullish; below → bearish.
//   V  Volume: a candle with volume well above its average votes in the candle's own direction (confirmation).
//   O  Open interest (forward test only, no OI history): OI rising with price confirms the move.
// Green when the score reaches +threshold, red at -threshold, otherwise neutral.
import { fundingAt, type Candle, type Funding } from "./hl";

export type FsvoConfig = {
  emaLen: number;            // trend EMA length (candles)
  volLen: number;            // volume average length (candles)
  volMult: number;           // volume spike = volume ≥ volMult × average
  fundingHot: number;        // hourly funding magnitude that counts as crowded (0.0000125 = 0.00125%/h ≈ 11%/yr)
  useFunding: boolean;
  useVolume: boolean;
  threshold: number;         // votes needed for green/red
};
export const DEFAULT_FSVO: FsvoConfig = { emaLen: 20, volLen: 20, volMult: 1.5, fundingHot: 0.00003, useFunding: true, useVolume: true, threshold: 2 };

export type State = 1 | -1 | 0;
export type Signal = { t: number; close: number; state: State; votes: { f: number; s: number; v: number; o: number } };

export function ema(xs: number[], len: number) {
  const k = 2 / (len + 1), out: number[] = [];
  xs.forEach((x, i) => out.push(i === 0 ? x : x * k + out[i - 1] * (1 - k)));
  return out;
}

/** One signal per closed candle (the state is known at the candle's close, t + interval). */
export function signals(c: Candle[], f: Funding[], cfg: FsvoConfig, oiChange?: (t: number) => number | null): Signal[] {
  const e = ema(c.map((x) => x.c), cfg.emaLen);
  const out: Signal[] = [];
  let volSum = 0;
  for (let i = 0; i < c.length; i++) {
    volSum += c[i].v;
    if (i >= cfg.volLen) volSum -= c[i - cfg.volLen].v;
    if (i < Math.max(cfg.emaLen, cfg.volLen)) continue;
    const avgVol = (volSum - c[i].v) / (cfg.volLen - 1);
    const dir = Math.sign(c[i].c - c[i].o);
    const s = Math.sign(c[i].c - e[i]);
    const v = cfg.useVolume && c[i].v >= cfg.volMult * avgVol ? dir : 0;
    const rate = fundingAt(f, c[i].t);
    const fv = cfg.useFunding && Math.abs(rate) >= cfg.fundingHot ? -Math.sign(rate) : 0;
    const oc = oiChange?.(c[i].t) ?? null;
    const o = oc === null || oc === 0 ? 0 : Math.sign(oc) > 0 ? dir : 0;
    const score = fv + s + v + o;
    const state: State = score >= cfg.threshold ? 1 : score <= -cfg.threshold ? -1 : 0;
    out.push({ t: c[i].t, close: c[i].c, state, votes: { f: fv, s, v, o } });
  }
  return out;
}

// ---------------------------------------------------------------- oscillator FSVO (matches the chart's indicator style)
// A WaveTrend-style oscillator: price's distance from its EMA, normalised by average deviation, then smoothed. The line
// is green while rising and red while falling; overbought/oversold bands sit around ±60. This approximates the chart's
// indicator until its exact formula (Pine source) is plugged in.
export type OscConfig = {
  n1: number;                      // channel length
  n2: number;                      // average length
  signal: "slope" | "cross";       // slope: green while the line rises; cross: line above its 4-bar average
  zone: number | null;             // if set, only go green below +zone and red above -zone (don't chase extremes)
};
export const DEFAULT_OSC: OscConfig = { n1: 10, n2: 21, signal: "slope", zone: null };

export function wavetrend(c: Candle[], n1: number, n2: number) {
  const ap = c.map((x) => (x.h + x.l + x.c) / 3);
  const esa = ema(ap, n1);
  const d = ema(ap.map((x, i) => Math.abs(x - esa[i])), n1);
  const ci = ap.map((x, i) => (d[i] ? (x - esa[i]) / (0.015 * d[i]) : 0));
  const wt1 = ema(ci, n2);
  const wt2 = wt1.map((_, i) => (i < 3 ? wt1[i] : (wt1[i] + wt1[i - 1] + wt1[i - 2] + wt1[i - 3]) / 4));
  return { wt1, wt2 };
}

export function oscSignals(c: Candle[], cfg: OscConfig): Signal[] {
  const { wt1, wt2 } = wavetrend(c, cfg.n1, cfg.n2);
  const out: Signal[] = [];
  for (let i = cfg.n1 + cfg.n2; i < c.length; i++) {
    let state: State = cfg.signal === "slope" ? (wt1[i] > wt1[i - 1] ? 1 : wt1[i] < wt1[i - 1] ? -1 : 0) : wt1[i] > wt2[i] ? 1 : wt1[i] < wt2[i] ? -1 : 0;
    if (cfg.zone !== null && ((state === 1 && wt1[i] > cfg.zone) || (state === -1 && wt1[i] < -cfg.zone))) state = 0;
    out.push({ t: c[i].t, close: c[i].c, state, votes: { f: 0, s: Math.round(wt1[i]), v: Math.round(wt2[i]), o: 0 } });
  }
  return out;
}
