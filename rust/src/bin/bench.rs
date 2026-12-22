//! Times both approaches on the shared inputs.
//!   cargo build --release && target/release/bench <inputs-dir> <out.json>
#[path = "../../support/mod.rs"]
mod support;

use std::hint::black_box;
use support::harness;

type Approach = fn(&[i64]) -> i64;

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let (dir, out) = (&args[1], &args[2]);
    let m = harness::read_manifest(dir);
    let approaches: [(&str, Approach); 2] =
        [("brute", container_water::brute), ("twoPointers", container_water::two_pointers)];
    let mut rows = Vec::new();
    for (approach, f) in approaches {
        for &n in m.sizes_for(approach) {
            let input = harness::load_input(dir, &m, n);
            let heights = input.get("heights").as_i64_vec();
            let expected = input.get("expected").as_i64();
            let call = || f(black_box(&heights));
            assert_eq!(call(), expected, "wrong answer at n={n}");
            let r = harness::measure(approach, n, call, &m.protocol);
            println!("rust     {:<11} n={:>9} median={:>14} ns runs={}", approach, n, r.median_ns, r.runs);
            rows.push(r);
        }
    }
    harness::write_results(out, &rows);
}
