//! The shared timing protocol (bench/inputs/manifest.json), the same in every language:
//! warm up for at least 1 s (and at least 2 calls), then time each call alone and report the
//! median and the spread. Only the call is timed.
use super::json::Json;
use std::hint::black_box;
use std::time::Instant;

pub struct Protocol {
    pub warmup_min_calls: u64,
    pub warmup_target_calls: u64,
    pub warmup_max_s: f64,
    pub min_runs: usize,
    pub target_s: f64,
    pub slow_min_runs: usize,
    pub slow_total_s: f64,
    pub max_runs: usize,
}

pub struct Manifest {
    pub sizes: Vec<(String, Vec<usize>)>,
    pub files: Vec<(String, String)>,
    pub protocol: Protocol,
}

impl Manifest {
    pub fn sizes_for(&self, approach: &str) -> &[usize] {
        &self.sizes.iter().find(|(k, _)| k == approach).expect("approach in manifest").1
    }
}

pub struct Row {
    pub approach: String,
    pub n: usize,
    pub median_ns: u64,
    pub p25_ns: u64,
    pub p75_ns: u64,
    pub min_ns: u64,
    pub max_ns: u64,
    pub runs: usize,
    pub warmup_calls: u64,
}

pub fn read_manifest(dir: &str) -> Manifest {
    let j = Json::parse_file(&format!("{dir}/manifest.json"));
    let p = j.get("protocol");
    let int = |k: &str| p.get(k).as_i64();
    let flt = |k: &str| p.get(k).as_f64();
    Manifest {
        sizes: j
            .get("sizes")
            .entries()
            .iter()
            .map(|(k, v)| (k.clone(), v.as_arr().iter().map(|x| x.as_i64() as usize).collect()))
            .collect(),
        files: j
            .get("files")
            .entries()
            .iter()
            .map(|(k, v)| (k.clone(), v.as_str().to_string()))
            .collect(),
        protocol: Protocol {
            warmup_min_calls: int("warmup_min_calls") as u64,
            warmup_target_calls: int("warmup_target_calls") as u64,
            warmup_max_s: flt("warmup_max_s"),
            min_runs: int("min_runs") as usize,
            target_s: flt("target_s"),
            slow_min_runs: int("slow_min_runs") as usize,
            slow_total_s: flt("slow_total_s"),
            max_runs: int("max_runs") as usize,
        },
    }
}

pub fn load_input(dir: &str, m: &Manifest, n: usize) -> Json {
    let key = n.to_string();
    let file = &m.files.iter().find(|(k, _)| *k == key).expect("input file in manifest").1;
    Json::parse_file(&format!("{dir}/{file}"))
}

/// Warm up, then time each call alone. `call` returns a number so nothing is optimized away.
pub fn measure<F: FnMut() -> i64>(approach: &str, n: usize, mut call: F, p: &Protocol) -> Row {
    let mut warm = 0u64;
    let start = Instant::now();
    loop {
        black_box(call());
        warm += 1;
        let s = start.elapsed().as_secs_f64();
        if warm >= p.warmup_min_calls && (warm >= p.warmup_target_calls || s >= p.warmup_max_s) {
            break;
        }
    }
    let mut times: Vec<u64> = Vec::new();
    let mut total = 0.0;
    loop {
        let t0 = Instant::now();
        let r = call();
        let ns = t0.elapsed().as_nanos() as u64;
        black_box(r);
        times.push(ns);
        total += ns as f64 / 1e9;
        let c = times.len();
        if c >= p.max_runs
            || (c >= p.min_runs && total >= p.target_s)
            || (c >= p.slow_min_runs && total >= p.slow_total_s)
        {
            break;
        }
    }
    times.sort_unstable();
    let at = |q: f64| times[(q * (times.len() - 1) as f64).floor() as usize];
    Row {
        approach: approach.to_string(),
        n,
        median_ns: at(0.5),
        p25_ns: at(0.25),
        p75_ns: at(0.75),
        min_ns: times[0],
        max_ns: times[times.len() - 1],
        runs: times.len(),
        warmup_calls: warm,
    }
}

pub fn write_results(out: &str, rows: &[Row]) {
    let version = std::env::var("RUSTC_VERSION").unwrap_or_else(|_| "unknown".into());
    let mut s = format!(
        "{{\n \"language\": \"rust\", \"toolchain\": \"rustc\", \"version\": \"{version}\",\n \"build\": \"cargo build --release (opt-level 3, bounds checks on, std only)\", \"results\": [\n"
    );
    for (i, r) in rows.iter().enumerate() {
        if i > 0 {
            s.push_str(",\n");
        }
        s.push_str(&format!(
            "  {{\"approach\": \"{}\", \"n\": {}, \"median_ns\": {}, \"p25_ns\": {}, \"p75_ns\": {}, \"min_ns\": {}, \"max_ns\": {}, \"runs\": {}, \"warmup_calls\": {}}}",
            r.approach, r.n, r.median_ns, r.p25_ns, r.p75_ns, r.min_ns, r.max_ns, r.runs, r.warmup_calls
        ));
    }
    s.push_str("\n ]\n}\n");
    std::fs::write(out, s).expect("write results");
}
