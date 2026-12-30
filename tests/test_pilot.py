import csv
from pathlib import Path

import pytest

from benchmark.pilot import compare


def cases():
    return list(csv.DictReader(Path("examples/pilot.csv").read_text().splitlines()))


def test_same_budget():
    r = compare(cases(), 900)
    assert r["baseline"]["critical_reached"] == 1
    assert r["assisted"]["critical_reached"] == 2 and r["extra_critical"] == 1
    assert r["assisted"]["critical_not_reached"] == 1
    assert all(arm["used_seconds"] <= 900 for arm in [r["assisted"], r["baseline"]])


def test_budget_below_first():
    r = compare(cases(), 2)
    assert r["extra_critical"] == 0 and r["baseline"]["precision"] is None


def test_no_positives():
    r = compare([dict(row, critical="0") for row in cases()], 1000)
    assert r["assisted"]["recall"] is None and r["baseline"]["recall_interval"] is None


@pytest.mark.parametrize(
    ("key", "val"),
    [
        ("baseline_rank", "2"),
        ("assisted_seconds", "-1"),
        ("case_id", "Q002"),
        ("critical", "unknown"),
        ("extra", ""),
    ],
)
def test_invalid_studies(key, val):
    rows = cases()
    rows[0][key] = val
    with pytest.raises(ValueError):
        compare(rows, 900)
