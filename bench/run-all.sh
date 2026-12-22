#!/bin/bash
# Time the same algorithm in every language, on the same inputs, with the same protocol.
#   bench/run-all.sh                 -> bench/results.json and bench/results.csv
#   LANGS="ocaml go" bench/run-all.sh   (only those; the other languages' results in bench/out stay, but only if they were measured on this
#                                        machine with these inputs (bench/out/provenance.json); otherwise it refuses: run the full set)
#   PYPY=1 bench/run-all.sh          also times the Python code on PyPy (labelled extra)
# Builds are optimized: C# and F# Release, OCaml `dune build --profile release` (native code),
# Rust `cargo build --release` (opt-level 3), Go `go build`, TypeScript compiled to JavaScript on Node, Python on CPython. Run it on an idle machine; results are for that machine only.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD IN=$PWD/bench/inputs OUT=$PWD/bench/out
LANGS_GIVEN=${LANGS:+1}
LANGS=${LANGS:-"csharp fsharp ocaml rust go typescript python"}
export PATH="$HOME/.cargo/bin:$PATH" DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1
mkdir -p "$OUT"

python3 bench/gen_inputs.py
if [[ -z "$LANGS_GIVEN" ]]; then
  rm -f "$OUT"/*.json
else
  # a partial rerun merges the other languages' cached results into this run's, so they must come from this machine and these inputs
  cached=""
  for f in "$OUT"/*.json; do
    [[ -e "$f" ]] || continue
    b=$(basename "$f" .json)
    case $b in machine|provenance) continue ;; esac
    [[ " $LANGS " == *" $b "* ]] || cached="$cached $b"
  done
  if [[ -n "$cached" ]]; then
    python3 bench/merge.py check "$OUT" || { echo "run-all: not merging the cached results of:$cached (see above). Run bench/run-all.sh without LANGS to measure everything again." >&2; exit 1; }
  else
    rm -f "$OUT/machine.json" "$OUT/provenance.json"
  fi
  for l in $LANGS; do rm -f "$OUT/$l.json"; done
fi
[[ -f "$OUT/machine.json" ]] || python3 bench/merge.py machine > "$OUT/machine.json"
[[ -f "$OUT/provenance.json" ]] || python3 bench/merge.py provenance > "$OUT/provenance.json"

for lang in $LANGS; do
  echo "== $lang"
  case $lang in
    csharp)
      proj=$(ls csharp/bench/*/*.csproj)
      dotnet build -c Release "$proj" -v quiet -nologo >/dev/null
      dotnet run -c Release --no-build --project "$proj" -- cross "$IN" "$OUT/csharp.json" ;;
    fsharp)
      proj=$(ls fsharp/bench/*.fsproj)
      dotnet build -c Release "$proj" -v quiet -nologo >/dev/null
      dotnet run -c Release --no-build --project "$proj" -- "$IN" "$OUT/fsharp.json" ;;
    ocaml)
      (cd ocaml && dune build --profile release ./bench/bench.exe && ./_build/default/bench/bench.exe "$IN" "$OUT/ocaml.json") ;;
    rust)
      (cd rust && cargo build --release --quiet --bin bench && RUSTC_VERSION=$(rustc --version | cut -d" " -f2) target/release/bench "$IN" "$OUT/rust.json") ;;
    go)
      (cd go && go build -o bin/bench ./cmd/bench && bin/bench "$IN" "$OUT/go.json") ;;
    typescript)
      (cd typescript && npm ci --silent && npm run --silent build && node dist/bench/bench.js "$IN" "$OUT/typescript.json") ;;
    python)
      (cd python && uv run --quiet python bench.py "$IN" "$OUT/python.json") ;;
  esac
done

if [[ -n "${PYPY:-}" ]]; then
  echo "== python on PyPy (labelled extra)"
  (cd python && uv run --quiet --no-project --python pypy python bench.py "$IN" "$OUT/python-pypy.json")
fi

python3 bench/merge.py merge "$OUT" bench/results.json bench/results.csv
