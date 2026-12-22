import itertools
import json
import random
from pathlib import Path

import pytest

from container import brute, two_pointers

CASES = json.loads((Path(__file__).parent.parent / "cases" / "cases.json").read_text())["cases"]
APPROACHES = {"brute": brute, "twoPointers": two_pointers}


@pytest.mark.parametrize("approach", APPROACHES)
@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_shared_case(approach, case):
    assert APPROACHES[approach](case["heights"]) == case["expected"]


def test_every_list_of_up_to_6_walls_of_height_0_to_4():
    lists = 0
    for n in range(7):
        for h in itertools.product(range(5), repeat=n):
            assert brute(list(h)) == two_pointers(list(h))
            lists += 1
    assert lists == 19_531


def test_random_lists_agree():
    rng = random.Random(20261130)
    for _ in range(1000):
        h = [rng.randint(0, 10_000) for _ in range(rng.randint(0, 120))]
        assert brute(h) == two_pointers(h)
