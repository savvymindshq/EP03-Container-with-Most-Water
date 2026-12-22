"""Container with most water.

Walls of the given heights stand one unit apart. Two walls and the floor hold water
up to the shorter wall. Both functions return the largest area. Heights are >= 0.
"""


def area(h: list[int], i: int, j: int) -> int:
    """Width times the shorter wall."""
    return (j - i) * min(h[i], h[j])


def brute(heights: list[int]) -> int:
    """Try every pair of walls: O(n^2) time, O(1) space."""
    best = 0
    n = len(heights)
    for i in range(n):
        for j in range(i + 1, n):
            best = max(best, area(heights, i, j))
    return best


def two_pointers(heights: list[int]) -> int:
    """Start at both ends; always move the shorter wall inward: O(n) time, O(1) space."""
    left, right = 0, len(heights) - 1
    best = 0
    while left < right:
        best = max(best, area(heights, left, right))
        if heights[left] < heights[right]:
            left += 1
        else:
            right -= 1
    return best
