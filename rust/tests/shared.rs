#[path = "../support/mod.rs"]
mod support;

use support::json::Json;
use support::rng::Rng;

fn cases() -> Vec<Json> {
    // `cargo test` runs from the rust/ folder; the shared cases are one level up.
    Json::parse_file("../cases/cases.json").get("cases").as_arr().to_vec()
}

type Approach = fn(&[i64]) -> i64;
const APPROACHES: [(&str, Approach); 2] =
    [("brute", container_water::brute), ("two_pointers", container_water::two_pointers)];

#[test]
fn shared_cases() {
    for c in cases() {
        let name = c.get("name").as_str().to_string();
        let heights = c.get("heights").as_i64_vec();
        let expected = c.get("expected").as_i64();
        for (approach, f) in APPROACHES {
            assert_eq!(f(&heights), expected, "{approach}/{name}");
        }
    }
}

/// Every list of up to 7 walls with heights 0 to 4: 97,656 lists.
#[test]
fn every_list_up_to_7_walls_of_height_0_to_4() {
    let mut lists = 0;
    for n in 0..=7usize {
        let mut h = vec![0i64; n];
        for code in 0..5usize.pow(n as u32) {
            let mut c = code;
            for slot in h.iter_mut() {
                *slot = (c % 5) as i64;
                c /= 5;
            }
            assert_eq!(container_water::brute(&h), container_water::two_pointers(&h), "{h:?}");
            lists += 1;
        }
    }
    assert_eq!(lists, 97_656);
}

#[test]
fn random_lists_agree() {
    let mut rng = Rng::new(20261130);
    for _ in 0..10_000 {
        let h: Vec<i64> = (0..rng.below(201)).map(|_| rng.range(0, 10_000)).collect();
        assert_eq!(container_water::brute(&h), container_water::two_pointers(&h), "{h:?}");
    }
}
