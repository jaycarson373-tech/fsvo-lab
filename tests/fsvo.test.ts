import { describe, expect, it } from "vitest";
import { signals, DEFAULT_FSVO, ema } from "../src/fsvo";
import { simulate, confluence, stepsFor, desired, HL_COSTS } from "../src/sim";
import { fundingAt, type Candle } from "../src/hl";

const mk = (closes: number[], vol = 100, t0 = 0, step = 60e3): Candle[] => closes.map((c, i) => ({ t: t0 + i * step, o: i ? closes[i - 1] : c, h: c, l: c, c, v: vol }));

describe("fsvo", () => {
  it("ema converges", () => { expect(ema([1, 1, 1, 1], 3).at(-1)).toBe(1); });
  it("goes green in an uptrend with volume, red in a downtrend", () => {
    const up = mk(Array.from({ length: 60 }, (_, i) => 100 + i));
    up[59].v = 1000;
    const s = signals(up, [], { ...DEFAULT_FSVO, useFunding: false });
    expect(s.at(-1)!.state).toBe(1);
    const down = mk(Array.from({ length: 60 }, (_, i) => 200 - i));
    down[59].v = 1000;
    expect(signals(down, [], { ...DEFAULT_FSVO, useFunding: false }).at(-1)!.state).toBe(-1);
  });
  it("hot positive funding votes bearish", () => {
    const flat = mk(Array.from({ length: 60 }, (_, i) => 100 + (i % 2)));
    const s = signals(flat, [{ t: 0, rate: 0.001 }], { ...DEFAULT_FSVO, threshold: 1, useVolume: false, emaLen: 20 });
    expect(s.every((x) => x.votes.f === -1)).toBe(true);
    expect(fundingAt([{ t: 0, rate: 1 }, { t: 10, rate: 2 }], 9)).toBe(1);
  });
});

describe("sim", () => {
  it("modes map states to positions", () => {
    expect(desired("flip", -1, 1)).toBe(-1);
    expect(desired("flip", 0, 1)).toBeNull();
    expect(desired("long-exit", -1, 1)).toBe(0);
    expect(desired("short-exit", 1, -1)).toBe(0);
    expect(desired("flat-on-neutral", 0, 1)).toBe(0);
  });
  it("charges fees both ways and funding while held", () => {
    const steps = [{ t: 0, price: 100, state: 1 as const }, { t: 7200e3, price: 100, state: -1 as const }];
    const r = simulate(steps, [{ t: 3600e3, rate: 0.001 }, { t: 7200e3, rate: 0.001 }], "long-exit");
    expect(r.trades).toBe(1);
    expect(r.list[0].funding).toBeCloseTo(-0.002);
    expect(r.list[0].ret).toBeCloseTo(-0.002 - 2 * (HL_COSTS.feeBps + HL_COSTS.slipBps) / 1e4);
  });
  it("a winning flip trade nets the move minus costs", () => {
    const r = simulate([{ t: 0, price: 100, state: 1 }, { t: 60e3, price: 110, state: -1 }, { t: 120e3, price: 99, state: 1 }], [], "flip");
    expect(r.trades).toBe(3);
    expect(r.list[0].ret).toBeCloseTo(0.1 - 0.0013);
    expect(r.list[1].ret).toBeCloseTo(1 - 99 / 110 - 0.0013, 3);
  });
  it("confluence only uses closed higher-timeframe candles and needs agreement for 'all'", () => {
    const fast = { interval: "1m" as const, sig: [0, 1, 2, 3].map((i) => ({ t: i * 60e3, close: 100, state: 1 as const, votes: { f: 0, s: 1, v: 0, o: 0 } })) };
    const slow = { interval: "3m" as const, sig: [{ t: 0, close: 100, state: 1 as const, votes: { f: 0, s: 1, v: 0, o: 0 } }] };
    const st = confluence([fast, slow], "all");
    expect(st.map((s) => s.state)).toEqual([0, 0, 1, 1]);               // the 3m candle closes at 3 minutes
    expect(stepsFor(fast.sig, "1m")[0].t).toBe(60e3);
  });
});

import { oscSignals, wavetrend, DEFAULT_OSC } from "../src/fsvo";
describe("oscillator", () => {
  it("is green while rising and red while falling", () => {
    const wave = mk(Array.from({ length: 200 }, (_, i) => 100 + 10 * Math.sin(i / 10)));
    const s = oscSignals(wave, DEFAULT_OSC);
    const { wt1 } = wavetrend(wave, 10, 21);
    const i = s.length - 1, k = wave.length - 1;
    expect(s[i].state).toBe(wt1[k] > wt1[k - 1] ? 1 : -1);
    expect(new Set(s.map((x) => x.state))).toEqual(new Set([1, -1]));
  });
  it("zone filter blocks longs when overbought", () => {
    const up = mk(Array.from({ length: 120 }, (_, i) => 100 * 1.01 ** i));
    expect(oscSignals(up, { ...DEFAULT_OSC, zone: 60 }).slice(-5).every((x) => x.state !== 1)).toBe(true);
  });
});
