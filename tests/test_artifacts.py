import csv
import json
import re
from pathlib import Path

from benchmark.audio import summarize
from scripts.demo import WEB, data, render


def test_demo_matches_rules_and_no_recordings():
    assert (WEB / "data.js").read_text() == render()
    cases = data()["examples"]
    assert [c["result"]["route"] for c in cases] == [
        "priority",
        "review",
        "review",
        "sample",
        "outside",
        "review",
    ]
    assert not any("audio" in t for c in cases for t in c["turns"])
    assert cases[0]["result"]["checks"][0]["at_ms"] == 3100
    assert not cases[4]["result"]["evidence"]
    assert len(data()["pilot"]) == 36


def test_public_ui_contract():
    markup = (WEB / "index.html").read_text()
    ids = re.findall(r' id="([^"]+)"', markup)
    assert len(ids) == len(set(ids))
    app = (WEB / "app.js").read_text()
    assert set(re.findall(r'\$\("([^"]+)"\)', app)) <= set(ids)
    assert "fetch(" not in app and "innerHTML" not in app
    assert "localService" in app


def test_benchmark_files():
    for model in ("base", "small"):
        root = Path("benchmark/results")
        with (root / f"reference-{model}.csv").open() as file:
            rows = list(csv.DictReader(file))
        report = json.loads((root / f"reference-{model}.json").read_text())
        for row in rows:
            for field in ("edits", "words", "target"):
                row[field] = int(row[field])
            for field in ("seconds", "compute"):
                row[field] = float(row[field])
        for condition, rec in report["conditions"].items():
            assert summarize([r for r in rows if r["condition"] == condition]) == rec
        extra = json.loads((root / f"filter-{model}.json").read_text())
        assert summarize(extra["rows"]) == extra["phone_noise_filtered"]
