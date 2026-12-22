using System.Text.Json;
using ContainerWater;

namespace ContainerWater.Tests;

public class ContainerTests
{
    record Case(string Name, int[] Heights, long Expected);

    static List<Case> LoadCases()
    {
        var path = Path.Combine(AppContext.BaseDirectory, "cases.json");
        using var doc = JsonDocument.Parse(File.ReadAllText(path));
        var opts = new JsonSerializerOptions(JsonSerializerDefaults.Web);
        return doc.RootElement.GetProperty("cases")
            .Deserialize<List<Case>>(opts)!;
    }

    // Every case in cases/cases.json, for both approaches.
    public static TheoryData<string, string> SharedCases()
    {
        var data = new TheoryData<string, string>();
        foreach (var c in LoadCases())
            foreach (var a in new[] { "brute", "twoPointers" })
                data.Add(a, c.Name);
        return data;
    }

    [Theory]
    [MemberData(nameof(SharedCases))]
    public void Shared_case(string approach, string name)
    {
        var c = LoadCases().Single(x => x.Name == name);
        long got = approach == "brute"
            ? Container.Brute(c.Heights)
            : Container.TwoPointers(c.Heights);
        Assert.Equal(c.Expected, got);
    }

    [Fact]
    public void Every_list_of_up_to_7_walls_of_height_0_to_4()
    {
        // Exhaustive: all 5^0 + 5^1 + ... + 5^7 = 97,656 lists.
        int lists = 0;
        for (int n = 0; n <= 7; n++)
        {
            int[] h = new int[n];
            int total = (int)Math.Pow(5, n);
            for (int code = 0; code < total; code++, lists++)
            {
                for (int k = 0, c = code; k < n; k++, c /= 5)
                    h[k] = c % 5;
                Assert.Equal(Container.Brute(h), Container.TwoPointers(h));
            }
        }
        Assert.Equal(97_656, lists);
    }

    [Fact]
    public void Random_lists_agree()
    {
        var rng = new Random(20261130);
        for (int k = 0; k < 10_000; k++)
        {
            int[] h = new int[rng.Next(0, 201)];
            for (int x = 0; x < h.Length; x++) h[x] = rng.Next(0, 10_001);
            Assert.Equal(Container.Brute(h), Container.TwoPointers(h));
        }
    }

    [Fact]
    public void Every_skipped_pair_is_no_better_than_the_pair_measured()
    {
        // The reason the method is safe. When the left wall is the
        // shorter one, every pair (left, k) with k < right is narrower
        // and no taller, so skipping them all loses nothing. Mirror
        // for the right wall. Checked on 2,000 random lists.
        var rng = new Random(11);
        long skipped = 0;
        for (int rep = 0; rep < 2000; rep++)
        {
            int[] h = new int[rng.Next(2, 120)];
            for (int x = 0; x < h.Length; x++) h[x] = rng.Next(0, 50);
            int left = 0, right = h.Length - 1;
            while (left < right)
            {
                long measured = Container.Area(h, left, right);
                bool moveLeft = h[left] < h[right];
                for (int k = left + 1; k < right; k++, skipped++)
                {
                    long other = moveLeft
                        ? Container.Area(h, left, k)
                        : Container.Area(h, k, right);
                    Assert.True(other <= measured);
                }
                if (moveLeft) left++; else right--;
            }
        }
        Assert.True(skipped > 1_000_000);
    }
}
