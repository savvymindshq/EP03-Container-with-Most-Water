"""Helpers for bench/run-all.sh (standard library only).

    python3 bench/merge.py machine                          -> machine info as JSON on stdout
    python3 bench/merge.py provenance                       -> where results measured now would come from (machine + inputs) as JSON
    python3 bench/merge.py check <out-dir>                  -> exit 0 when the results cached in <out-dir> come from this machine and
                                                               these inputs (out/provenance.json); exit 1, saying why, when they do not
    python3 bench/merge.py merge <out-dir> <json> <csv>     -> one results.json and a chart-ready CSV (refuses mixed provenance)
"""
import hashlib
import csv
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

FIELDS = ["median_ns", "p25_ns", "p75_ns", "min_ns", "max_ns", "runs", "warmup_calls"]


def sh(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def machine():
    if platform.system() == "Darwin":
        chip = sh(["sysctl", "-n", "machdep.cpu.brand_string"])
        mem = int(sh(["sysctl", "-n", "hw.memsize"]) or 0)
        os_name = f"macOS {platform.mac_ver()[0]}"
    else:
        chip = next((l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")), "")
        mem = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
        os_name = platform.platform()
    return {"chip": chip, "arch": platform.machine(), "os": os_name, "cores": os.cpu_count(),
            "memory_gb": round(mem / 2**30), "date_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def provenance():
    """What a result depends on besides the code: the machine (without the date) and the exact input files."""
    inputs = Path(__file__).resolve().parent / "inputs"
    h = hashlib.sha256()
    for p in sorted(inputs.glob("*.json")):
        h.update(p.name.encode() + b"\0" + p.read_bytes() + b"\0")
    return {"machine": {k: v for k, v in machine().items() if k != "date_utc"}, "inputs_sha256": h.hexdigest()}


def check(out_dir):
    """Problems (list of strings) that stop cached results in `out_dir` from being merged with results measured now.
    Results from before provenance.json existed are accepted when machine.json is this machine; the inputs cannot be verified."""
    out, now = Path(out_dir), provenance()
    stamp = out / "provenance.json"
    if stamp.exists():
        then = json.loads(stamp.read_text())
    elif (out / "machine.json").exists():
        old = json.loads((out / "machine.json").read_text())
        then = {"machine": {k: v for k, v in old.items() if k != "date_utc"}, "inputs_sha256": now["inputs_sha256"]}
        print("warning: the cached results have no provenance.json; trusting machine.json, the inputs cannot be verified", file=sys.stderr)
        if then["machine"] == now["machine"]:
            stamp.write_text(json.dumps(now, indent=1))
    else:
        return ["the cached results have neither provenance.json nor machine.json"]
    problems = []
    if then.get("machine") != now["machine"]:
        problems.append(f"the cached results were measured on a different machine ({then.get('machine')}), this one is {now['machine']}")
    if then.get("inputs_sha256") != now["inputs_sha256"]:
        problems.append("the cached results were measured on different inputs (bench/inputs changed since)")
    return problems


def merge(out_dir, json_path, csv_path):
    out = Path(out_dir)
    stamp = out / "provenance.json"
    if not stamp.exists() or json.loads(stamp.read_text()) != provenance():
        sys.exit("refusing to merge: bench/out/provenance.json is missing or does not match this machine and these inputs; run bench/run-all.sh without LANGS")
    manifest = json.loads((out.parent / "inputs" / "manifest.json").read_text())
    langs = [json.loads(p.read_text()) for p in sorted(out.glob("*.json")) if p.name not in ("machine.json", "provenance.json")]
    doc = {
        "problem": manifest["problem"],
        "note": "One machine, the same algorithm, the same inputs. Not a language ranking.",
        "machine": json.loads((out / "machine.json").read_text()),
        "inputs": {"seed": manifest["seed"], "sizes": manifest["sizes"]},
        "protocol": manifest["protocol"],
        "languages": langs,
    }
    Path(json_path).write_text(json.dumps(doc, indent=1))
    with open(csv_path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["problem", "language", "toolchain", "version", "approach", "n", *FIELDS])
        for lang in langs:
            for r in lang["results"]:
                w.writerow([manifest["problem"], lang["language"], lang["toolchain"], lang["version"],
                            r["approach"], r["n"], *[r[f] for f in FIELDS]])
    print(f"wrote {json_path} and {csv_path}: {len(langs)} languages")
    for lang in langs:
        for approach, sizes in manifest["sizes"].items():
            top = max(sizes)
            row = next((r for r in lang["results"] if r["approach"] == approach and r["n"] == top), None)
            if row:
                print(f"  {lang['language']:14s} {approach:12s} n={top:>9,}  median {row['median_ns'] / 1e6:12.3f} ms")


if __name__ == "__main__":
    if sys.argv[1] == "machine":
        print(json.dumps(machine(), indent=1))
    elif sys.argv[1] == "provenance":
        print(json.dumps(provenance(), indent=1))
    elif sys.argv[1] == "check":
        problems = check(sys.argv[2])
        for p in problems:
            print(p, file=sys.stderr)
        sys.exit(1 if problems else 0)
    else:
        merge(*sys.argv[2:5])
