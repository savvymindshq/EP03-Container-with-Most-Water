// Package containerwater: walls of the given heights stand one unit
// apart; two walls and the floor hold water up to the shorter wall.
// Both functions return the largest area. Heights are >= 0.
package containerwater

// Area is width times the shorter wall.
func Area(h []int, i, j int) int {
	return (j - i) * min(h[i], h[j])
}

// Brute tries every pair of walls: O(n^2) time, O(1) space.
func Brute(heights []int) int {
	best := 0
	for i := 0; i < len(heights); i++ {
		for j := i + 1; j < len(heights); j++ {
			best = max(best, Area(heights, i, j))
		}
	}
	return best
}

// TwoPointers starts at both ends and always moves the shorter wall
// inward: O(n) time, O(1) space.
func TwoPointers(heights []int) int {
	left, right := 0, len(heights)-1
	best := 0
	for left < right {
		best = max(best, Area(heights, left, right))
		if heights[left] < heights[right] {
			left++
		} else {
			right--
		}
	}
	return best
}
