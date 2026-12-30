"""Compare two review lists using the same labeled calls and a fixed time budget.

The positive label comes from an independent review. No scores or labels are inferred here.
"""

import argparse
import csv
import json
import math
import re

FIELDS = {
    "case_id",
    "critical",
    "baseline_rank",
    "assisted_rank",
    "baseline_seconds",
    "assisted_seconds",
}


def wilson(found, total):
    if not total:
        return None
    z = 1.96
    p = found / total
    center = p + z * z / (2 * total)
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    return [
        round(max(0, (center - half) / (1 + z * z / total)), 4),
        round(min(1, (center + half) / (1 + z * z / total)), 4),
    ]


def compare(records, budget):
    if not records or type(budget) is not int or budget < 1:
        raise ValueError("empty study or bad budget")
    ids = set()
    for row in records:
        if (
            set(row) != FIELDS
            or not re.fullmatch(r"Q[0-9]{3,7}", row["case_id"])
            or row["case_id"] in ids
        ):
            raise ValueError("expected unique study keys and fixed columns")
        ids.add(row["case_id"])
        if row["critical"] not in ("0", "1"):
            raise ValueError("use adjudicated binary labels")
        for key in FIELDS - {"case_id", "critical"}:
            if not re.fullmatch("[1-9][0-9]{0,7}", row[key]):
                raise ValueError("invalid rank or cost")
    positives = sum(int(r["critical"]) for r in records)

    def evaluate(arm):
        rank = arm + "_rank"
        if {int(r[rank]) for r in records} != set(range(1, len(records) + 1)):
            raise ValueError("ranks must be a permutation of 1..N")
        used = reviewed = hits = 0
        for r in sorted(records, key=lambda r: int(r[rank])):
            cost = int(r[arm + "_seconds"])
            if used + cost > budget:
                break
            used += cost
            reviewed += 1
            hits += int(r["critical"])
        return dict(
            reviewed=reviewed,
            used_seconds=used,
            critical_reached=hits,
            critical_not_reached=positives - hits,
            noncritical_reviewed=reviewed - hits,
            recall=hits / positives if positives else None,
            precision=hits / reviewed if reviewed else None,
            recall_interval=wilson(hits, positives),
        )

    baseline = evaluate("baseline")
    assisted = evaluate("assisted")
    return dict(
        calls=len(records),
        critical=positives,
        budget_seconds=budget,
        baseline=baseline,
        assisted=assisted,
        extra_critical=assisted["critical_reached"] - baseline["critical_reached"],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("csv_path")
    p.add_argument("--seconds", type=int, default=900)
    args = p.parse_args()
    try:
        with open(args.csv_path, encoding="utf-8", newline="") as source:
            reader = csv.DictReader(source)
            if len(reader.fieldnames or []) != len(FIELDS):
                raise ValueError
            print(json.dumps(compare(list(reader), args.seconds), indent=2))
    except (OSError, ValueError, TypeError, csv.Error):
        p.error("invalid study input, see examples/pilot.csv")
