//! Container with the most water: walls of the given heights stand one unit apart; two walls
//! and the floor hold water up to the shorter wall. Both functions return the largest area.
//! Heights are >= 0.

/// Width times the shorter wall.
pub fn area(h: &[i64], i: usize, j: usize) -> i64 {
    (j - i) as i64 * h[i].min(h[j])
}

/// Try every pair of walls: O(n²) time, O(1) space.
pub fn brute(heights: &[i64]) -> i64 {
    let mut best = 0;
    for i in 0..heights.len() {
        for j in i + 1..heights.len() {
            best = best.max(area(heights, i, j));
        }
    }
    best
}

/// Start at both ends and always move the shorter wall inward: O(n) time, O(1) space.
pub fn two_pointers(heights: &[i64]) -> i64 {
    if heights.is_empty() {
        return 0;
    }
    let (mut left, mut right) = (0, heights.len() - 1);
    let mut best = 0;
    while left < right {
        best = best.max(area(heights, left, right));
        if heights[left] < heights[right] {
            left += 1;
        } else {
            right -= 1;
        }
    }
    best
}
