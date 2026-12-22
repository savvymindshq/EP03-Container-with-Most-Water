// The shared timing protocol (bench/inputs/manifest.json). Only the call is timed.
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

export type Protocol = {
  warmup_min_calls: number; warmup_target_calls: number; warmup_max_s: number;
  min_runs: number; target_s: number; slow_min_runs: number; slow_total_s: number; max_runs: number;
};
export type Manifest = { sizes: Record<string, number[]>; files: Record<string, string>; protocol: Protocol };

export let sink = 0; // keeps results alive

export function measure(call: () => number, p: Protocol) {
  let warm = 0;
  const start = process.hrtime.bigint();
  for (;;) {
    sink += call();
    warm++;
    const s = Number(process.hrtime.bigint() - start) / 1e9;
    if (warm >= p.warmup_min_calls && (warm >= p.warmup_target_calls || s >= p.warmup_max_s)) break;
  }
  const times: number[] = [];
  let total = 0;
  for (;;) {
    const t0 = process.hrtime.bigint();
    const r = call();
    const ns = Number(process.hrtime.bigint() - t0);
    sink += r;
    times.push(ns);
    total += ns / 1e9;
    const n = times.length;
    if (n >= p.max_runs || (n >= p.min_runs && total >= p.target_s) || (n >= p.slow_min_runs && total >= p.slow_total_s)) break;
  }
  times.sort((a, b) => a - b);
  const at = (q: number) => times[Math.floor(q * (times.length - 1))];
  return { median_ns: at(0.5), p25_ns: at(0.25), p75_ns: at(0.75), min_ns: times[0],
    max_ns: times[times.length - 1], runs: times.length, warmup_calls: warm };
}

export const readJson = <T>(dir: string, file: string): T => JSON.parse(readFileSync(join(dir, file), "utf8"));

export function writeResults(out: string, results: object[]) {
  writeFileSync(out, JSON.stringify({
    language: "typescript", toolchain: "node", version: process.version,
    build: "tsc to ES2023 JavaScript, run on Node (V8)", results,
  }, null, 1));
}
