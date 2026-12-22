module ContainerWater.Tests

open System
open System.IO
open System.Text.Json
open Xunit
open ContainerWater.Solution

type Case = { Name: string; Heights: int[]; Expected: int64 }

let private cases =
    let path = Path.Combine(AppContext.BaseDirectory, "cases.json")
    use doc = JsonDocument.Parse(File.ReadAllText path)
    [ for c in doc.RootElement.GetProperty("cases").EnumerateArray() ->
        { Name = c.GetProperty("name").GetString()
          Heights = c.GetProperty("heights").Deserialize<int[]>()
          Expected = c.GetProperty("expected").GetInt64() } ]

let private approaches = dict [ "brute", brute; "twoPointers", twoPointers ]

let sharedCases () : obj[] seq =
    seq { for c in cases do for a in [ "brute"; "twoPointers" ] -> [| box a; box c.Name |] }

[<Theory; MemberData(nameof sharedCases)>]
let ``shared case`` (approach: string, name: string) =
    let c = cases |> List.find (fun x -> x.Name = name)
    Assert.Equal(c.Expected, approaches[approach] c.Heights)

[<Fact>]
let ``every list of up to 7 walls of height 0 to 4`` () =
    let mutable lists = 0
    for n in 0..7 do
        let h = Array.zeroCreate n
        for code in 0 .. pown 5 n - 1 do
            let mutable c = code
            for k in 0 .. n - 1 do
                h[k] <- c % 5
                c <- c / 5
            Assert.Equal(brute h, twoPointers h)
            lists <- lists + 1
    Assert.Equal(97_656, lists)
