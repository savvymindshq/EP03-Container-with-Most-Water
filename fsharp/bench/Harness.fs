/// The shared timing protocol (bench/inputs/manifest.json):
/// warm up, then time each call alone. Only the call is timed.
module Harness

open System
open System.Diagnostics
open System.IO
open System.Text.Json
open System.Text.Json.Nodes

let mutable sink = 0L // keeps results alive

let measure (call: unit -> int64) (p: JsonElement) : JsonObject =
    let gi (k: string) = p.GetProperty(k).GetInt32()
    let gd (k: string) = p.GetProperty(k).GetDouble()
    let mutable warm = 0
    let sw = Stopwatch.StartNew()
    let mutable warming = true
    while warming do
        sink <- sink + call ()
        warm <- warm + 1
        let s = sw.Elapsed.TotalSeconds
        if warm >= gi "warmup_min_calls" && (warm >= gi "warmup_target_calls" || s >= gd "warmup_max_s") then
            warming <- false
    let times = ResizeArray<int64>()
    let mutable total = 0.0
    let mutable running = true
    while running do
        let t0 = Stopwatch.GetTimestamp()
        let r = call ()
        let t1 = Stopwatch.GetTimestamp()
        sink <- sink + r
        let ns = int64 (float (t1 - t0) * 1e9 / float Stopwatch.Frequency)
        times.Add ns
        total <- total + float ns / 1e9
        let n = times.Count
        if n >= gi "max_runs"
           || (n >= gi "min_runs" && total >= gd "target_s")
           || (n >= gi "slow_min_runs" && total >= gd "slow_total_s") then
            running <- false
    times.Sort()
    let at q = times[int (Math.Floor(q * float (times.Count - 1)))]
    JsonObject(
        dict [ "median_ns", JsonValue.Create(at 0.5) :> JsonNode
               "p25_ns", JsonValue.Create(at 0.25)
               "p75_ns", JsonValue.Create(at 0.75)
               "min_ns", JsonValue.Create(times[0])
               "max_ns", JsonValue.Create(times[times.Count - 1])
               "runs", JsonValue.Create(times.Count)
               "warmup_calls", JsonValue.Create(warm) ])

let readJson (dir: string) (file: string) =
    JsonDocument.Parse(File.ReadAllText(Path.Combine(dir, file)))

/// Measure one approach at one size and print a progress line.
let record (rows: JsonArray) (approach: string) (n: int) call (protocol: JsonElement) =
    let row = measure call protocol
    row["approach"] <- JsonValue.Create(approach)
    row["n"] <- JsonValue.Create(n)
    rows.Add row
    printfn "fsharp   %-8s n=%9d median=%14d ns runs=%d" approach n (row["median_ns"].GetValue<int64>()) (row["runs"].GetValue<int>())

let writeResults (out: string) (rows: JsonArray) =
    let doc =
        JsonObject(
            dict [ "language", JsonValue.Create("fsharp") :> JsonNode
                   "toolchain", JsonValue.Create("dotnet")
                   "version", JsonValue.Create(Environment.Version.ToString())
                   "build", JsonValue.Create("Release, RyuJIT, tiered compilation on (default)")
                   "results", rows ])
    File.WriteAllText(out, doc.ToJsonString(JsonSerializerOptions(WriteIndented = true)))
