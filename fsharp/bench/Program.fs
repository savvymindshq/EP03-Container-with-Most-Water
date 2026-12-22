// Time both approaches on the shared inputs:
//   dotnet run -c Release --project bench -- <inputs-dir> <out.json>
open System.Text.Json
open System.Text.Json.Nodes
open ContainerWater.Solution

[<EntryPoint>]
let main argv =
    let dir, out = argv[0], argv[1]
    use manifest = Harness.readJson dir "manifest.json"
    let root = manifest.RootElement
    let approaches = dict [ "brute", brute; "twoPointers", twoPointers ]
    let rows = JsonArray()
    for approach in [ "brute"; "twoPointers" ] do
        for size in root.GetProperty("sizes").GetProperty(approach).EnumerateArray() do
            let n = size.GetInt32()
            use input = Harness.readJson dir (root.GetProperty("files").GetProperty(string n).GetString())
            let e = input.RootElement
            let heights = e.GetProperty("heights").Deserialize<int[]>()
            let want = e.GetProperty("expected").GetInt64()
            let f = approaches[approach]
            let call () = f heights
            if call () <> want then failwithf "wrong answer at n=%d" n
            Harness.record rows approach n call (root.GetProperty "protocol")
    Harness.writeResults out rows
    0
