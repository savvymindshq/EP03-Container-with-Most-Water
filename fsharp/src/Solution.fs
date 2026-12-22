/// Container with most water. Walls of the given heights stand one unit
/// apart; two walls and the floor hold water up to the shorter wall.
/// Both functions return the largest area. Heights are >= 0.
/// The tail-recursive helpers compile to plain loops.
module ContainerWater.Solution

/// Width times the shorter wall, in int64: int * int can overflow.
let area (h: int[]) i j = int64 (j - i) * int64 (min h[i] h[j])

/// Try every pair of walls: O(n^2) time, O(1) space.
let brute (heights: int[]) : int64 =
    let n = heights.Length
    let rec scan i j best =
        if i >= n - 1 then best
        elif j >= n then scan (i + 1) (i + 2) best
        else scan i (j + 1) (max best (area heights i j))
    scan 0 1 0L

/// Start at both ends; always move the shorter wall inward:
/// O(n) time, O(1) space.
let twoPointers (heights: int[]) : int64 =
    let rec step left right best =
        if left >= right then best
        else
            let best = max best (area heights left right)
            if heights[left] < heights[right] then step (left + 1) right best
            else step left (right - 1) best
    step 0 (heights.Length - 1) 0L
