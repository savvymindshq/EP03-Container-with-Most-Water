import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { brute, twoPointers } from "../src/container.js";

type Case = { name: string; heights: number[]; expected: number };

// dist/test/ -> repo root
const casesUrl = new URL("../../../cases/cases.json", import.meta.url);
const cases: Case[] = JSON.parse(readFileSync(casesUrl, "utf8")).cases;
const approaches = { brute, twoPointers };

for (const c of cases) {
  for (const [name, f] of Object.entries(approaches)) {
    test(`${name}: ${c.name}`, () => {
      assert.equal(f(c.heights), c.expected);
    });
  }
}

test("every list of up to 7 walls of height 0 to 4", () => {
  let lists = 0;
  for (let n = 0; n <= 7; n++) {
    const h = new Array<number>(n).fill(0);
    for (let code = 0; code < 5 ** n; code++, lists++) {
      for (let k = 0, c = code; k < n; k++, c = Math.floor(c / 5)) h[k] = c % 5;
      assert.equal(brute(h), twoPointers(h));
    }
  }
  assert.equal(lists, 97_656);
});
