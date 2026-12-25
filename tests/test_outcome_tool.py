"""Smoke test for tools/outcome_test.py on synthetic (random) people: the tool
must run end to end and, with no real signal, report no strong effect."""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))

import outcome_test as ot  # noqa: E402


def _rows(n=80):
    rng = random.Random(5)
    return [dict(group="random", year=rng.randint(1900, 1990), month=rng.randint(1, 12),
                 day=rng.randint(1, 28), hour=rng.randint(0, 23), minute=rng.randint(0, 59),
                 tz_offset=5.5, latitude=rng.uniform(8, 30), longitude=rng.uniform(70, 88))
            for _ in range(n)]


def test_tool_runs_and_finds_nothing_in_random_people():
    groups = ot.build(_rows(), controls=3, seed=1)
    people = groups["random"]
    assert len(people) > 60
    res = ot.compare(people, perms=500, seed=1)
    assert len(res) == 6
    for r in res:
        assert 0.0 < r["p"] <= 1.0
        assert abs(r["diff"]) < 6          # random people: no systematic gap
        assert 0.4 < r["auc"] < 0.6
