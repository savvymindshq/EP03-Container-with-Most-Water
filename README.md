# Container with most water

![ci](https://github.com/savvymindshq/EP03-Container-with-Most-Water/actions/workflows/ci.yml/badge.svg)

Companion code for the Savvy Minds video [I Skipped 128 Million Checks With One Rule](https://youtu.be/jwlUavMtiUY).

## The problem, in our own words

A row of vertical walls stands one unit apart, each with its own height. Pick two walls. Together with the floor they hold water up to the height of the shorter wall, so the amount is the distance between them times the shorter height. Find the largest amount any two walls can hold.

## The principle

Start with the two outer walls: the widest container. To find a bigger one you must give up width, so you need a taller short wall. Moving the taller wall inward can never help: the water is still capped by the same shorter wall, and the width shrinks. So always move the shorter wall. Every pair you skip that way is narrower and no taller than the pair you just measured, which is why skipping it is safe. One pass, two pointers.

| Approach | Name in every language | Time | Extra space |
|---|---|---|---|
| Try every pair of walls | `brute` / `Brute` | O(n²) | O(1) |
| Two pointers, move the shorter wall | `twoPointers` / `TwoPointers` / `two_pointers` | O(n) | O(1) |

C# detail shown in the video: the area is computed in `long`, because width × height of two `int` values can pass `int.MaxValue`. A shared test case (`area above the 32-bit range`) pins it in every language.

## Run it

Every language reads the same test cases from [`cases/cases.json`](cases/cases.json) and adds its own checks (for example, every list of up to 7 walls with heights 0 to 4, compared against brute force).

| Language | Folder | Test | Benchmark |
|---|---|---|---|
| C# (.NET 10) | [`csharp/`](csharp) | `dotnet test -c Release` | `dotnet run -c Release --project bench/ContainerWater.Bench` (BenchmarkDotNet) |
| F# (.NET 10) | [`fsharp/`](fsharp) | `dotnet test -c Release` | via `bench/run-all.sh` |
| OCaml 5.2+ (dune 3) | [`ocaml/`](ocaml) | `dune test --force` | via `bench/run-all.sh` |
| Rust (stable, edition 2021, std only) | [`rust/`](rust) | `cargo test` | via `bench/run-all.sh` (`cargo build --release`) |
| Python 3.12+ | [`python/`](python) | `uv run pytest` | via `bench/run-all.sh` |
| Go 1.24+ | [`go/`](go) | `go test ./...` | via `bench/run-all.sh` |
| TypeScript (Node 24+) | [`typescript/`](typescript) | `npm ci && npm test` | via `bench/run-all.sh` |

Run the commands from inside each folder. CI runs every language's tests on each push ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)).

## Comparing languages

```sh
bench/run-all.sh            # all seven languages -> bench/results.json and bench/results.csv
PYPY=1 bench/run-all.sh     # also times the Python code on PyPy, labelled as an extra
```

How it stays fair:

- **Same inputs.** `bench/gen_inputs.py` writes the inputs once: n wall heights from 0 to 10,000, drawn with a fixed seed per size, plus the expected answer.
- **Same algorithm.** Every language runs the same loops over a plain array, with the same small `area` helper.
- **Optimized builds.** C# and F# in Release, OCaml with `dune build --profile release` (native code), Rust with `cargo build --release` (opt-level 3; bounds checks stay on), Go with `go build`, TypeScript compiled to JavaScript and run on Node, Python on CPython (PyPy only as a labelled extra).
- **Warm-up, then many runs.** Each measurement first warms up for at least 1 s (and at least 2 calls), so the JIT runtimes (.NET's tiered compilation, V8, PyPy) are running optimized code before timing starts. Then it times each call alone until it has at least 5 runs and 0.5 s (or 3 runs and 3 s for slow cases), and reports the median and the spread (25th and 75th percentile, min and max). Only the call is timed: no process start, file loading or JIT outside the warm-up.

Differences we could not avoid: heights are 32-bit in C# and F# (areas in 64-bit), 64-bit in Go, doubles in TypeScript, unbounded in Python. F# loops are tail-recursive functions that compile to plain loops. OCaml integers are 63-bit and Rust's are 64-bit (`i64`); both languages bounds-check every array access.

**These results come from one machine. They are not a language ranking.** A language's speed depends on its runtime and on the problem; the complexity class matters more than the language.

## Licence

[MIT](LICENSE)
