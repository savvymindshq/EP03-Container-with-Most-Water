using System.Diagnostics;
using System.Text.Json;
using System.Text.Json.Nodes;

// The timing protocol every language follows (bench/inputs/manifest.json):
// warm up, then time each call alone and report the median and spread.
// Only the call is timed: no loading, parsing or process start.
public sealed record Stats(
    long MedianNs, long P25Ns, long P75Ns, long MinNs, long MaxNs,
    int Runs, int WarmupCalls);

public static class Harness
{
    public static long Sink;   // keeps results alive

    public static Stats Measure(Func<long> call, JsonElement p)
    {
        int wMin = p.GetProperty("warmup_min_calls").GetInt32();
        int wTarget = p.GetProperty("warmup_target_calls").GetInt32();
        double wMax = p.GetProperty("warmup_max_s").GetDouble();
        int minRuns = p.GetProperty("min_runs").GetInt32();
        double target = p.GetProperty("target_s").GetDouble();
        int slowRuns = p.GetProperty("slow_min_runs").GetInt32();
        double slowTotal = p.GetProperty("slow_total_s").GetDouble();
        int maxRuns = p.GetProperty("max_runs").GetInt32();

        int warm = 0;
        var sw = Stopwatch.StartNew();
        while (true)
        {
            Sink += call();
            warm++;
            double s = sw.Elapsed.TotalSeconds;
            if (warm >= wMin && (warm >= wTarget || s >= wMax)) break;
        }

        var times = new List<long>();
        double total = 0;
        while (true)
        {
            long t0 = Stopwatch.GetTimestamp();
            long r = call();
            long t1 = Stopwatch.GetTimestamp();
            Sink += r;
            long ns = (long)((t1 - t0) * 1e9 / Stopwatch.Frequency);
            times.Add(ns);
            total += ns / 1e9;
            int n = times.Count;
            if (n >= maxRuns) break;
            if (n >= minRuns && total >= target) break;
            if (n >= slowRuns && total >= slowTotal) break;
        }
        times.Sort();
        long At(double q) => times[(int)Math.Floor(q * (times.Count - 1))];
        return new Stats(At(0.5), At(0.25), At(0.75), times[0],
            times[^1], times.Count, warm);
    }

    public static JsonObject Row(string approach, int n, Stats s) => new()
    {
        ["approach"] = approach, ["n"] = n,
        ["median_ns"] = s.MedianNs, ["p25_ns"] = s.P25Ns,
        ["p75_ns"] = s.P75Ns, ["min_ns"] = s.MinNs, ["max_ns"] = s.MaxNs,
        ["runs"] = s.Runs, ["warmup_calls"] = s.WarmupCalls,
    };

    public static void WriteResults(string outPath, JsonArray rows)
    {
        var doc = new JsonObject
        {
            ["language"] = "csharp",
            ["toolchain"] = "dotnet",
            ["version"] = Environment.Version.ToString(),
            ["build"] = "Release, RyuJIT, tiered compilation on (default)",
            ["results"] = rows,
        };
        File.WriteAllText(outPath, doc.ToJsonString(
            new JsonSerializerOptions { WriteIndented = true }));
    }
}
