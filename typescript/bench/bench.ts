// Time both approaches on the shared inputs:  node dist/bench/bench.js <inputs-dir> <out.json>
import { brute, twoPointers } from "../src/container.js";
import { measure, readJson, writeResults, type Manifest } from "./harness.js";

const [dir, out] = process.argv.slice(2);
const m = readJson<Manifest>(dir, "manifest.json");
const approaches: Record<string, (h: number[]) => number> = { brute, twoPointers };
const rows: object[] = [];

for (const approach of ["brute", "twoPointers"]) {
  const f = approaches[approach];
  for (const n of m.sizes[approach]) {
    const input = readJson<{ heights: number[]; expected: number }>(dir, m.files[String(n)]);
    const call = () => f(input.heights);
    if (call() !== input.expected) throw new Error(`wrong answer at n=${n}`);
    const s = measure(call, m.protocol);
    rows.push({ approach, n, ...s });
    console.log(`node     ${approach.padEnd(11)} n=${String(n).padStart(9)} median=${String(s.median_ns).padStart(14)} ns runs=${s.runs}`);
  }
}
writeResults(out, rows);
