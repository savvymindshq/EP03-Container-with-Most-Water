//! Shared helpers for the tests and the benchmark: a small JSON reader (std only, no crates),
//! a seeded random generator and the timing protocol. Included with `#[path]` by both.
#![allow(dead_code)]

pub mod harness;
pub mod json;
pub mod rng;
