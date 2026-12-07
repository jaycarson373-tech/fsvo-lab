// Hyperliquid market history: candles (up to the last 5,000 per interval) and hourly funding, cached on disk so a
// backtest grid doesn't refetch. Public API, no key.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const INFO = "https://api.hyperliquid.xyz/info";
export type Interval = "1m" | "3m" | "5m" | "15m" | "30m" | "1h" | "4h";
export const MS: Record<Interval, number> = { "1m": 60e3, "3m": 180e3, "5m": 300e3, "15m": 900e3, "30m": 1800e3, "1h": 3600e3, "4h": 14400e3 };
export type Candle = { t: number; o: number; h: number; l: number; c: number; v: number };
export type Funding = { t: number; rate: number };

async function info<T>(body: unknown): Promise<T> {
  for (let i = 0; ; i++) {
    const r = await fetch(INFO, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    if (r.ok) return (await r.json()) as T;
    if (i >= 4 || r.status < 429) throw new Error(`Hyperliquid ${r.status}`);
    await new Promise((res) => setTimeout(res, 1000 * 2 ** i));
  }
}

const cached = async <T>(dir: string, key: string, maxAgeMs: number, load: () => Promise<T>): Promise<T> => {
  mkdirSync(dir, { recursive: true });
  const f = join(dir, key + ".json");
  if (existsSync(f)) {
    const v = JSON.parse(readFileSync(f, "utf8")) as { at: number; data: T };
    if (Date.now() - v.at < maxAgeMs) return v.data;
  }
  const data = await load();
  writeFileSync(f, JSON.stringify({ at: Date.now(), data }));
  return data;
};

export async function candles(coin: string, interval: Interval, opts: { dir?: string; maxAgeMs?: number; end?: number } = {}): Promise<Candle[]> {
  const load = async () => {
    const end = opts.end ?? Date.now();
    const rows = await info<{ t: number; o: string; h: string; l: string; c: string; v: string }[]>({ type: "candleSnapshot", req: { coin, interval, startTime: end - 5000 * MS[interval], endTime: end } });
    return rows.map((r) => ({ t: r.t, o: +r.o, h: +r.h, l: +r.l, c: +r.c, v: +r.v }));
  };
  return opts.dir ? cached(opts.dir, `c-${coin}-${interval}`, opts.maxAgeMs ?? 30 * 60e3, load) : load();
}

export async function funding(coin: string, start: number, opts: { dir?: string; maxAgeMs?: number } = {}): Promise<Funding[]> {
  const load = async () => {
    const out: Funding[] = [];
    let from = start;
    for (let page = 0; page < 40; page++) {
      const rows = await info<{ fundingRate: string; time: number }[]>({ type: "fundingHistory", coin, startTime: from });
      if (!rows.length) break;
      out.push(...rows.map((r) => ({ t: r.time, rate: +r.fundingRate })));
      if (rows.length < 500) break;
      from = rows[rows.length - 1].time + 1;
    }
    return out;
  };
  return opts.dir ? cached(opts.dir, `f-${coin}-${Math.floor(start / 86400e3)}`, opts.maxAgeMs ?? 60 * 60e3, load) : load();
}

/** The funding rate in force at time t (the last hourly print at or before t). */
export function fundingAt(f: Funding[], t: number) {
  let lo = 0, hi = f.length - 1, ans = 0;
  while (lo <= hi) { const mid = (lo + hi) >> 1; if (f[mid].t <= t) { ans = f[mid].rate; lo = mid + 1; } else hi = mid - 1; }
  return ans;
}
