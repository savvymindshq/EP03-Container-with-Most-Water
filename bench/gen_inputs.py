"""Write the benchmark inputs once, so every language times identical data.

    python3 bench/gen_inputs.py        -> bench/inputs/manifest.json + one JSON file per size

Each input is n wall heights from 0 to 10,000, drawn with a fixed seed per size.
The expected answer is computed here once; every language checks it before timing.
"""
import json
import random
from pathlib import Path

PROBLEM = "container-with-most-water"
SEED = 20261130
SIZES = {
    "brute": [1_000, 2_000, 4_000, 8_000],
    "twoPointers": [1_000, 2_000, 4_000, 8_000, 64_000, 512_000, 4_096_000],
}
PROTOCOL = {
    "warmup": "repeat for at least 1.0 s and at least 2 calls, so JIT runtimes (.NET tiered compilation, V8, PyPy) reach optimized code before timing",
    "measure": "time each call; stop at (>= 5 runs and >= 0.5 s) or (>= 3 runs and >= 3.0 s) or 1000 runs",
    "warmup_min_calls": 2, "warmup_target_calls": 1_000_000_000, "warmup_max_s": 1.0,
    "min_runs": 5, "target_s": 0.5, "slow_min_runs": 3, "slow_total_s": 3.0, "max_runs": 1000,
}
OUT = Path(__file__).resolve().parent / "inputs"


def most_water(h):
    left, right, best = 0, len(h) - 1, 0
    while left < right:
        best = max(best, (right - left) * min(h[left], h[right]))
        if h[left] < h[right]:
            left += 1
        else:
            right -= 1
    return best


def main():
    OUT.mkdir(exist_ok=True)
    files = {}
    for n in sorted({n for sizes in SIZES.values() for n in sizes}):
        rng = random.Random(SEED + n)
        heights = [rng.randint(0, 10_000) for _ in range(n)]
        name = f"n-{n}.json"
        (OUT / name).write_text(json.dumps({"n": n, "heights": heights, "expected": most_water(heights)},
                                           separators=(",", ":")))
        files[str(n)] = name
    manifest = {"problem": PROBLEM, "seed": SEED, "sizes": SIZES, "files": files, "protocol": PROTOCOL}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(f"wrote {len(files)} inputs to {OUT}")


if __name__ == "__main__":
    main()
