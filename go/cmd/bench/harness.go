package main

import (
	"encoding/json"
	"math"
	"os"
	"path/filepath"
	"runtime"
	"sort"
	"time"
)

// Protocol is the shared timing protocol from bench/inputs/manifest.json.
type Protocol struct {
	WarmupMinCalls    int     `json:"warmup_min_calls"`
	WarmupTargetCalls int     `json:"warmup_target_calls"`
	WarmupMaxS        float64 `json:"warmup_max_s"`
	MinRuns           int     `json:"min_runs"`
	TargetS           float64 `json:"target_s"`
	SlowMinRuns       int     `json:"slow_min_runs"`
	SlowTotalS        float64 `json:"slow_total_s"`
	MaxRuns           int     `json:"max_runs"`
}

type Manifest struct {
	Sizes    map[string][]int  `json:"sizes"`
	Files    map[string]string `json:"files"`
	Protocol Protocol          `json:"protocol"`
}

type Row struct {
	Approach    string `json:"approach"`
	N           int    `json:"n"`
	MedianNs    int64  `json:"median_ns"`
	P25Ns       int64  `json:"p25_ns"`
	P75Ns       int64  `json:"p75_ns"`
	MinNs       int64  `json:"min_ns"`
	MaxNs       int64  `json:"max_ns"`
	Runs        int    `json:"runs"`
	WarmupCalls int    `json:"warmup_calls"`
}

var sink int64 // keeps results alive

// Measure warms up, then times each call alone. Only the call is timed.
func Measure(call func() int64, p Protocol) Row {
	warm, start := 0, time.Now()
	for {
		sink += call()
		warm++
		s := time.Since(start).Seconds()
		if warm >= p.WarmupMinCalls && (warm >= p.WarmupTargetCalls || s >= p.WarmupMaxS) {
			break
		}
	}
	var times []int64
	total := 0.0
	for {
		t0 := time.Now()
		r := call()
		ns := time.Since(t0).Nanoseconds()
		sink += r
		times = append(times, ns)
		total += float64(ns) / 1e9
		n := len(times)
		if n >= p.MaxRuns || (n >= p.MinRuns && total >= p.TargetS) || (n >= p.SlowMinRuns && total >= p.SlowTotalS) {
			break
		}
	}
	sort.Slice(times, func(a, b int) bool { return times[a] < times[b] })
	at := func(q float64) int64 { return times[int(math.Floor(q*float64(len(times)-1)))] }
	return Row{MedianNs: at(0.5), P25Ns: at(0.25), P75Ns: at(0.75), MinNs: times[0],
		MaxNs: times[len(times)-1], Runs: len(times), WarmupCalls: warm}
}

func readManifest(dir string) Manifest {
	var m Manifest
	must(json.Unmarshal(mustRead(filepath.Join(dir, "manifest.json")), &m))
	return m
}

func writeResults(out string, rows []Row) {
	doc := map[string]any{
		"language": "go", "toolchain": "go", "version": runtime.Version(),
		"build": "go build (default optimizations, gc compiler)", "results": rows,
	}
	b, err := json.MarshalIndent(doc, "", " ")
	must(err)
	must(os.WriteFile(out, b, 0o644))
}

func mustRead(path string) []byte {
	b, err := os.ReadFile(path)
	must(err)
	return b
}

func must(err error) {
	if err != nil {
		panic(err)
	}
}
