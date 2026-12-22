package containerwater

import (
	"encoding/json"
	"math/rand"
	"os"
	"testing"
)

type testCase struct {
	Name     string `json:"name"`
	Heights  []int  `json:"heights"`
	Expected int    `json:"expected"`
}

var approaches = map[string]func([]int) int{"brute": Brute, "twoPointers": TwoPointers}

func TestSharedCases(t *testing.T) {
	raw, err := os.ReadFile("../cases/cases.json")
	if err != nil {
		t.Fatal(err)
	}
	var doc struct {
		Cases []testCase `json:"cases"`
	}
	if err := json.Unmarshal(raw, &doc); err != nil {
		t.Fatal(err)
	}
	for _, c := range doc.Cases {
		for name, f := range approaches {
			t.Run(name+"/"+c.Name, func(t *testing.T) {
				if got := f(c.Heights); got != c.Expected {
					t.Fatalf("want %d, got %d", c.Expected, got)
				}
			})
		}
	}
}

func TestEveryListUpTo7WallsOfHeight0To4(t *testing.T) {
	lists := 0
	for n := 0; n <= 7; n++ {
		h := make([]int, n)
		total := 1
		for k := 0; k < n; k++ {
			total *= 5
		}
		for code := 0; code < total; code++ {
			for k, c := 0, code; k < n; k, c = k+1, c/5 {
				h[k] = c % 5
			}
			if Brute(h) != TwoPointers(h) {
				t.Fatalf("mismatch on %v", h)
			}
			lists++
		}
	}
	if lists != 97_656 {
		t.Fatalf("lists = %d", lists)
	}
}

func TestRandomListsAgree(t *testing.T) {
	rng := rand.New(rand.NewSource(20261130))
	for k := 0; k < 10_000; k++ {
		h := make([]int, rng.Intn(201))
		for x := range h {
			h[x] = rng.Intn(10_001)
		}
		if Brute(h) != TwoPointers(h) {
			t.Fatalf("mismatch on %v", h)
		}
	}
}
