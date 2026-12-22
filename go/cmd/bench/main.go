// Command bench times both approaches on the shared inputs.
//
//	go build -o bin/bench ./cmd/bench && bin/bench <inputs-dir> <out.json>
package main

import (
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strconv"

	"containerwater"
)

var approaches = map[string]func([]int) int{
	"brute":       containerwater.Brute,
	"twoPointers": containerwater.TwoPointers,
}

func main() {
	dir, out := os.Args[1], os.Args[2]
	m := readManifest(dir)
	var rows []Row
	for _, approach := range []string{"brute", "twoPointers"} {
		f := approaches[approach]
		for _, n := range m.Sizes[approach] {
			var in struct {
				Heights  []int `json:"heights"`
				Expected int   `json:"expected"`
			}
			must(json.Unmarshal(mustRead(filepath.Join(dir, m.Files[strconv.Itoa(n)])), &in))
			call := func() int64 { return int64(f(in.Heights)) }
			if call() != int64(in.Expected) {
				panic(fmt.Sprintf("wrong answer at n=%d", n))
			}
			r := Measure(call, m.Protocol)
			r.Approach, r.N = approach, n
			rows = append(rows, r)
			fmt.Printf("go       %-11s n=%9d median=%14d ns runs=%d\n", approach, n, r.MedianNs, r.Runs)
		}
	}
	writeResults(out, rows)
}
