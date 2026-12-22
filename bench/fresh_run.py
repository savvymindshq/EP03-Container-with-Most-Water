"""The Big O Bench timing rule as a runner: every (language, approach, size) runs ALONE in a FRESH process, warms up
on its own input for at least 200 calls and at least 2 s (so .NET, V8 and PyPy reach fully optimised code), and only
then is timed. Rounds are interleaved, and the reported value is the lowest median of the rounds.

    python3 bench/fresh_run.py <out-dir> [rounds=3]
Uses each language's ordinary bench program (the one bench/run-all.sh runs) with an input folder that holds exactly one
approach at one size (the other approach's size list is empty), so nothing else runs in that process. "python" is PyPy (series rule). Both approaches are timed at
the same sizes, so comparisons are like for like. Writes <out-dir>/runs.jsonl, results.json, results.csv, machine.json.
"""
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = Path.home()
PYPY = os.environ.get("PYPY_BIN", str(HOME / ".local/share/uv/python/pypy-3.12.14-macos-aarch64-none/bin/pypy3.12"))
NODE = os.environ.get("NODE_BIN", "/opt/homebrew/bin/node")
DOTNET = os.environ.get("DOTNET_BIN", str(HOME / ".dotnet/dotnet"))
SIZES = [1_000, 8_000]
APPROACHES = ["brute", "twoPointers"]
LANGS = os.environ.get("LANGS", "csharp fsharp ocaml rust go typescript python").split()
NAMES = {"csharp": "C#", "fsharp": "F#", "ocaml": "OCaml", "rust": "Rust", "go": "Go", "typescript": "TypeScript", "python": "Python"}
PROTOCOL = {
    "warmup": "repeat for at least 2.0 s and at least 200 calls, alone in a fresh process, so JIT runtimes reach fully optimised code before timing",
    "measure": "time each call; stop at (>= 5 runs and >= 0.5 s) or (>= 3 runs and >= 3.0 s) or 1000 runs",
    "warmup_min_calls": 200, "warmup_target_calls": 1_000_000_000, "warmup_max_s": 2.0,
    "min_runs": 5, "target_s": 0.5, "slow_min_runs": 3, "slow_total_s": 3.0, "max_runs": 1000,
    "unit": "one call = one array of n wall heights",
}
BUILD = [
    ("csharp", [DOTNET, "build", "-c", "Release", "csharp/bench/ContainerWater.Bench/ContainerWater.Bench.csproj", "-v", "quiet", "-nologo"], ROOT),
    ("fsharp", [DOTNET, "build", "-c", "Release", "fsharp/bench/ContainerWater.FSharp.Bench.fsproj", "-v", "quiet", "-nologo"], ROOT),
    ("ocaml", ["dune", "build", "--profile", "release", "./bench/bench.exe"], ROOT / "ocaml"),
    ("rust", ["cargo", "build", "--release", "--quiet", "--bin", "bench"], ROOT / "rust"),
    ("go", ["go", "build", "-o", "bin/bench", "./cmd/bench"], ROOT / "go"),
    ("typescript", ["sh", "-c", "npm ci --silent && npm run --silent build"], ROOT / "typescript"),
]


def cmd(lang, inputs, out):
    return {
        "csharp": ([DOTNET, "csharp/bench/ContainerWater.Bench/bin/Release/net10.0/ContainerWater.Bench.dll", "cross", inputs, out], ROOT),
        "fsharp": ([DOTNET, "fsharp/bench/bin/Release/net10.0/ContainerWater.FSharp.Bench.dll", inputs, out], ROOT),
        "ocaml": (["ocaml/_build/default/bench/bench.exe", inputs, out], ROOT),
        "rust": (["rust/target/release/bench", inputs, out], ROOT),
        "go": (["go/bin/bench", inputs, out], ROOT),
        "typescript": ([NODE, "typescript/dist/bench/bench.js", inputs, out], ROOT),
        "python": ([PYPY, "bench.py", inputs, out], ROOT / "python"),
    }[lang]


def fmt(ns):
    # one unit everywhere, so nobody has to convert: microseconds
    return f"{ns / 1e3:,.2f} µs"


def main(out_dir, rounds=3):
    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1", DOTNET_ROOT=str(Path(DOTNET).parent),
               RUSTC_VERSION=subprocess.run(["rustc", "--version"], capture_output=True, text=True).stdout.split()[1])
    print("building every language, optimised ...", flush=True)
    for lang, c, cwd in BUILD:
        if lang in LANGS:
            subprocess.run(c, cwd=cwd, env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run([sys.executable, "bench/gen_inputs.py"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    src = ROOT / "bench" / "inputs"
    one = ROOT / "bench" / "fresh-inputs"
    for a in APPROACHES:
        for n in SIZES:
            d = one / f"{a}-{n}"
            d.mkdir(parents=True, exist_ok=True)
            f = d / f"n-{n}.json"
            if not f.exists():
                os.link(src / f"n-{n}.json", f)
            (d / "manifest.json").write_text(json.dumps({"problem": "container-with-most-water", "sizes": {x: ([n] if x == a else []) for x in APPROACHES},
                                                           "files": {str(n): f.name}, "protocol": PROTOCOL}, indent=1))
    machine = {"date_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "platform": platform.platform(),
               "chip": subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip(),
               "python_means": subprocess.run([PYPY, "--version"], capture_output=True, text=True).stdout.strip().replace("\n", " "),
               "protocol": PROTOCOL, "rounds": rounds}
    (out / "machine.json").write_text(json.dumps(machine, indent=1))
    print(f"one fresh process per measurement: {len(LANGS)} languages x {len(APPROACHES)} approaches x {len(SIZES)} sizes x {rounds} rounds", flush=True)
    runs = []
    with open(out / "runs.jsonl", "a") as log:
        for r in range(1, rounds + 1):
            for n in SIZES:
                for a in APPROACHES:
                    for lang in LANGS:
                        res = out / "tmp.json"
                        c, cwd = cmd(lang, str(one / f"{a}-{n}"), str(res))
                        load = os.getloadavg()[0]
                        t = time.time()
                        subprocess.run(c, cwd=cwd, env=env, check=True, stdout=subprocess.DEVNULL)
                        d = json.loads(res.read_text())
                        row = d["results"][0]
                        assert len(d["results"]) == 1 and row["approach"] == a and row["n"] == n
                        rec = {"round": r, "language": lang, "reported_language": d.get("language"), "version": d.get("version"),
                               "approach": a, "n": n, **row, "load_before": round(load, 1), "wall_s": round(time.time() - t, 2)}
                        rec["load_after"] = round(os.getloadavg()[0], 1)
                        runs.append(rec)
                        log.write(json.dumps(rec) + "\n")
                        log.flush()
                        print(f"round {r}  {NAMES[lang]:<10}  {a:<6}  n = {n:>9,}   {fmt(row['median_ns']):>10} per call   "
                              f"warm-up {row['warmup_calls']:>9,} calls, timed {row['runs']:>4}", flush=True)
    res.unlink(missing_ok=True)
    best = {}
    for x in runs:
        k = (x["language"], x["approach"], x["n"])
        if k not in best or x["median_ns"] < best[k]["median_ns"]:
            best[k] = x
    rows = [best[(l, a, n)] for n in SIZES for a in APPROACHES for l in LANGS]
    loads = [x["load_before"] for x in runs] + [x["load_after"] for x in runs]
    machine["load_average_1min"] = {"min": min(loads), "max": max(loads), "mean": round(sum(loads) / len(loads), 1),
                                    "note": "os.getloadavg()[0] sampled right before and after each run; per-run values are in runs.jsonl"}
    (out / "machine.json").write_text(json.dumps(machine, indent=1))
    (out / "results.json").write_text(json.dumps({"machine": machine, "results": rows}, indent=1))
    with open(out / "results.csv", "w") as f:
        f.write("language,approach,n,median_ns,p25_ns,p75_ns,runs,warmup_calls,round\n")
        for x in rows:
            f.write(f"{x['language']},{x['approach']},{x['n']},{x['median_ns']},{x['p25_ns']},{x['p75_ns']},{x['runs']},{x['warmup_calls']},{x['round']}\n")
    print("\nlowest median of the rounds, per call (one array)")
    for n in SIZES:
        print(f"\n  n = {n:,}          {'every pair':>14}  {'two pointers':>14}")
        for l in LANGS:
            print(f"  {NAMES[l]:<12}        {fmt(best[(l, 'brute', n)]['median_ns']):>14}  {fmt(best[(l, 'twoPointers', n)]['median_ns']):>14}")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 3)
