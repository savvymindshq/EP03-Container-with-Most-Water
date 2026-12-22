namespace ContainerWater;

// Walls of the given heights stand one unit apart. Two walls and
// the floor hold water up to the shorter wall. Heights are >= 0.
public static class Container
{
    // Try every pair of walls: O(n^2) time, O(1) space.
    public static long Brute(ReadOnlySpan<int> heights)
    {
        long best = 0;
        for (int i = 0; i < heights.Length; i++)
            for (int j = i + 1; j < heights.Length; j++)
                best = Math.Max(best, Area(heights, i, j));
        return best;
    }

    // Start at both ends; always move the shorter wall inward:
    // O(n) time, O(1) space.
    public static long TwoPointers(ReadOnlySpan<int> heights)
    {
        int left = 0, right = heights.Length - 1;
        long best = 0;
        while (left < right)
        {
            best = Math.Max(best, Area(heights, left, right));
            if (heights[left] < heights[right]) left++;
            else right--;
        }
        return best;
    }

    // Width times the shorter wall, in long: int * int can overflow.
    public static long Area(ReadOnlySpan<int> h, int i, int j) =>
        (long)(j - i) * Math.Min(h[i], h[j]);
}
