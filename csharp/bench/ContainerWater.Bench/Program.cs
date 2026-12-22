using System.Text.Json;
using System.Text.Json.Nodes;
using BenchmarkDotNet.Attributes;
using BenchmarkDotNet.Configs;
using BenchmarkDotNet.Exporters.Json;
using Perfolizer.Horology;
using BenchmarkDotNet.Jobs;
using BenchmarkDotNet.Reports;
using BenchmarkDotNet.Running;
using ContainerWater;

// Three modes, all with -c Release:
//   cross <inputs-dir> <out.json>  same inputs and protocol as the
//                                  other languages (bench/run-all.sh)
//   trace <out-dir>                work counts and the example trace
//   [BenchmarkDotNet arguments]    the C# timing curve for the video
switch (args)
{
    case ["cross", var inputs, var output]:
        Cross.Run(inputs, output);
        return;
    case ["trace", var dir]:
        Trace.Write(dir);
        return;
}
// A long warm-up (40 iterations of about 0.1 s, or 40 calls for the
// slowest sizes) so every size is timed on .NET's optimized tier.
// With a short warm-up the slowest sizes made too few calls to leave
// the first, quickly compiled tier, and their times jumped around.
var job = Job.Default
    .WithLaunchCount(1)
    .WithWarmupCount(40)
    .WithIterationTime(TimeInterval.FromMilliseconds(100))
    .WithIterationCount(15);
var config = DefaultConfig.Instance
    .AddJob(job)
    .AddExporter(JsonExporter.Full)
    // every time in the printed summary table in one unit: microseconds
    .WithSummaryStyle(SummaryStyle.Default.WithTimeUnit(TimeUnit.Microsecond));
BenchmarkSwitcher.FromAssembly(typeof(GrowingInputs).Assembly)
    .Run(args, config);

static class Input
{
    // Random wall heights from 0 to 10,000, fixed seed per size.
    public static int[] Walls(int n)
    {
        var rng = new Random(n);
        var h = new int[n];
        for (int k = 0; k < n; k++) h[k] = rng.Next(0, 10_001);
        return h;
    }
}

[MemoryDiagnoser]
public class GrowingInputs
{
    int[] heights = [];

    [Params(1_000, 2_000, 4_000, 8_000, 16_000)]
    public int N;

    [GlobalSetup]
    public void Setup() => heights = Input.Walls(N);

    [Benchmark(Baseline = true)]
    public long Brute() => Container.Brute(heights);

    [Benchmark]
    public long TwoPointers() => Container.TwoPointers(heights);
}

// Two pointers alone, on inputs far past where brute force is practical.
[MemoryDiagnoser]
public class TwoPointersLarge
{
    int[] heights = [];

    [Params(128_000, 512_000, 2_048_000, 8_192_000)]
    public int N;

    [GlobalSetup]
    public void Setup() => heights = Input.Walls(N);

    [Benchmark]
    public long TwoPointers() => Container.TwoPointers(heights);
}

static class Trace
{
    static readonly JsonSerializerOptions Indented =
        new() { WriteIndented = true };

    public static void Write(string dir)
    {
        int[] ex = [2, 6, 3, 8, 4, 7, 1];
        var steps = new List<object>();
        int left = 0, right = ex.Length - 1;
        long best = 0;
        while (left < right)
        {
            long area = Container.Area(ex, left, right);
            best = Math.Max(best, area);
            string move = ex[left] < ex[right] ? "left" : "right";
            steps.Add(new
            {
                left, right, hl = ex[left], hr = ex[right],
                width = right - left, area, best, move,
            });
            if (move == "left") left++; else right--;
        }

        // Pairs looked at: brute force n(n-1)/2, two pointers n-1.
        var work = new List<object>();
        foreach (int n in new[] { 1_000, 2_000, 4_000, 8_000, 16_000,
                                  32_000 })
        {
            int[] h = Input.Walls(n);
            if (Container.Brute(h) != Container.TwoPointers(h))
                throw new InvalidOperationException($"mismatch at {n}");
            work.Add(new { n, brutePairs = (long)n * (n - 1) / 2,
                           twoPointerPairs = n - 1,
                           maxArea = Container.TwoPointers(h) });
        }

        var json = JsonSerializer.Serialize(new
        {
            heights = ex,
            answerBrute = Container.Brute(ex),
            answerTwoPointers = Container.TwoPointers(ex),
            steps, work,
            skippedPairsInTest = SkippedPairs(),
        }, Indented);
        Directory.CreateDirectory(dir);
        File.WriteAllText(Path.Combine(dir, "trace.json"), json);
        Console.WriteLine(json);
    }

    // Same lists as the test "Every_skipped_pair_is_no_better...":
    // counts the skipped pairs and how many beat the measured pair.
    static object SkippedPairs()
    {
        var rng = new Random(11);
        long skipped = 0, better = 0;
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
                    if (other > measured) better++;
                }
                if (moveLeft) left++; else right--;
            }
        }
        return new { lists = 2000, skipped, better };
    }
}

static class Cross
{
    public static void Run(string dir, string outPath)
    {
        using var manifest = JsonDocument.Parse(
            File.ReadAllText(Path.Combine(dir, "manifest.json")));
        var root = manifest.RootElement;
        var rows = new JsonArray();
        foreach (var approach in root.GetProperty("sizes").EnumerateObject())
        {
            foreach (var size in approach.Value.EnumerateArray())
            {
                int n = size.GetInt32();
                var file = root.GetProperty("files")
                    .GetProperty(n.ToString()).GetString()!;
                using var input = JsonDocument.Parse(
                    File.ReadAllText(Path.Combine(dir, file)));
                var e = input.RootElement;
                int[] heights = e.GetProperty("heights").Deserialize<int[]>()!;
                long want = e.GetProperty("expected").GetInt64();

                Func<long> call = approach.Name switch
                {
                    "brute" => () => Container.Brute(heights),
                    "twoPointers" => () => Container.TwoPointers(heights),
                    _ => throw new ArgumentException(approach.Name),
                };
                if (call() != want)
                    throw new InvalidOperationException($"wrong at {n}");
                var stats = Harness.Measure(call, root.GetProperty("protocol"));
                rows.Add(Harness.Row(approach.Name, n, stats));
                Console.WriteLine($"csharp {approach.Name,-11} n={n,9:N0} " +
                    $"median={stats.MedianNs,14:N0} ns runs={stats.Runs}");
            }
        }
        Harness.WriteResults(outPath, rows);
    }
}
