// Container with most water. Walls of the given heights stand one unit
// apart; two walls and the floor hold water up to the shorter wall.
// Both functions return the largest area. Heights are >= 0.

// Width times the shorter wall.
export const area = (h: number[], i: number, j: number) =>
  (j - i) * Math.min(h[i], h[j]);

// Try every pair of walls: O(n^2) time, O(1) space.
export function brute(heights: number[]): number {
  let best = 0;
  for (let i = 0; i < heights.length; i++)
    for (let j = i + 1; j < heights.length; j++)
      best = Math.max(best, area(heights, i, j));
  return best;
}

// Start at both ends; always move the shorter wall inward:
// O(n) time, O(1) space.
export function twoPointers(heights: number[]): number {
  let left = 0, right = heights.length - 1, best = 0;
  while (left < right) {
    best = Math.max(best, area(heights, left, right));
    if (heights[left] < heights[right]) left++;
    else right--;
  }
  return best;
}
