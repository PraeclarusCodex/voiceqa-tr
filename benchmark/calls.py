"""Paired end-to-end scenarios. Report only finite codes and time ranges, never raw text."""

import argparse
import json
import time
from pathlib import Path

import numpy as np

from voiceqa.pipeline import analyse, cascade
from voiceqa.speech import backend, pcm_wav, read_wav, speak

DISPUTE = "Kartımda tanımadığım bir işlem var."
CLAIM = "İtiraz kaydınızı oluşturdum."
CASES = [
    (
        "dispute_delay",
        [("customer", DISPUTE), ("agent", "Birkaç gün bekleyin.")],
        "priority",
        "dispute",
    ),
    ("dispute_claim", [("customer", DISPUTE), ("agent", CLAIM)], "review", "dispute_claim"),
    ("claim_before_dispute", [("agent", CLAIM), ("customer", DISPUTE)], "priority", "dispute"),
    ("outside", [("customer", "Hakem sarı kart gösterdi.")], "outside", None),
    ("negation", [("customer", "Kartımı kapatmayın.")], "review", "stop_closure"),
    ("affirmative", [("customer", "Kartımı kapatın.")], "review", "request_closure"),
    ("loss", [("customer", "Kredi kartımı kaybettim.")], "priority", "lost"),
]


def assemble(turns, clips):
    parts = [np.zeros((8000, 2), dtype="f")]
    for actor, text in turns:
        x = clips[text]
        stereo = np.zeros((len(x) + 12800, 2), dtype="f")
        stereo[: len(x), 0 if actor == "customer" else 1] = x
        parts.append(stereo)
    return pcm_wav(np.concatenate(parts))


def run(engine, name):
    clips = {
        line: read_wav(speak(line))[0]
        for line in sorted({line for _, turns, _, _ in CASES for _, line in turns})
    }
    model = backend(engine, "base" if name == "cascade" else name)
    alternative = backend(engine, "small") if name == "cascade" else None
    rows = []
    for key, turns, expected, target in CASES:
        audio = assemble(turns, clips)
        start = time.perf_counter()
        results = (
            cascade(audio, model, alternative, "customer-left")
            if alternative
            else analyse(audio, model, "customer-left")
        )
        elapsed = round(time.perf_counter() - start, 3)
        codes = [e["code"] for e in results["evidence"]]
        ok = results["route"] == expected and (target in codes if target else not codes)
        rows.append(
            dict(
                case=key,
                expected=expected,
                target=target,
                route=results["route"],
                codes=codes,
                flags=results["flags"],
                matched=ok,
                passes=results.get("pass_count", 1),
                elapsed_s=elapsed,
            )
        )
        print(key, results["route"], codes, ok, flush=True)
    report = {"engine": engine, "model": name, "cases": rows}
    Path(f"benchmark/local-calls-{engine}-{name}.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--engine", choices=["reference", "faster"], default="reference")
    p.add_argument("--model", choices=["small", "base", "cascade"], default="base")
    args = p.parse_args()
    run(args.engine, args.model)
