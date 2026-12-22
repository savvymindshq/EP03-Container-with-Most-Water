"""Time both approaches on the shared inputs (bench/inputs/), following the shared protocol.

    python bench.py <inputs-dir> <out.json>
Only the call is timed: loading and checking the input happen outside the timed region.
"""
import json
import platform
import sys
import time
from pathlib import Path

from container import brute, two_pointers

APPROACHES = {"brute": brute, "twoPointers": two_pointers}


def measure(call, p):
    warm, t_start = 0, time.perf_counter()
    while True:
        call()
        warm += 1
        s = time.perf_counter() - t_start
        if warm >= p["warmup_min_calls"] and (warm >= p["warmup_target_calls"] or s >= p["warmup_max_s"]):
            break
    times, total = [], 0.0
    while True:
        t0 = time.perf_counter_ns()
        call()
        t1 = time.perf_counter_ns()
        times.append(t1 - t0)
        total += (t1 - t0) / 1e9
        n = len(times)
        if n >= p["max_runs"]:
            break
        if n >= p["min_runs"] and total >= p["target_s"]:
            break
        if n >= p["slow_min_runs"] and total >= p["slow_total_s"]:
            break
    times.sort()
    at = lambda q: times[int(q * (len(times) - 1))]
    return {"median_ns": at(0.5), "p25_ns": at(0.25), "p75_ns": at(0.75),
            "min_ns": times[0], "max_ns": times[-1], "runs": len(times), "warmup_calls": warm}


def main(inputs: str, out: str):
    d = Path(inputs)
    manifest = json.loads((d / "manifest.json").read_text())
    impl = platform.python_implementation()
    rows = []
    for approach, sizes in manifest["sizes"].items():
        f = APPROACHES[approach]
        for n in sizes:
            data = json.loads((d / manifest["files"][str(n)]).read_text())
            heights = data["heights"]
            if f(heights) != data["expected"]:
                raise SystemExit(f"wrong answer at n={n}")
            stats = measure(lambda: f(heights), manifest["protocol"])
            rows.append({"approach": approach, "n": n, **stats})
            print(f"{impl.lower():8s} {approach:11s} n={n:>9,} median={stats['median_ns']:>14,} ns runs={stats['runs']}", flush=True)
    Path(out).write_text(json.dumps({
        "language": "python" if impl == "CPython" else f"python-{impl.lower()}",
        "toolchain": impl, "version": platform.python_version(),
        "build": f"{impl} {platform.python_version()}, no extensions", "results": rows}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
