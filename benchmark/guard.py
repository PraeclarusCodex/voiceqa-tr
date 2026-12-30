"""Report the cost of rejecting acoustically uncertain input, including good clips lost."""

import json
from collections import Counter
from pathlib import Path

import numpy as np

from voiceqa.pipeline import signal_gate
from voiceqa.speech import read_wav, speak

from .audio import CASES, variants


def main():
    conditions = {
        name: Counter() for name in ("clean", "phone", "phone_noise", "unseen_20db", "unseen_5db")
    }
    for i, (_, line, _) in enumerate(CASES):
        x = read_wav(speak(line))[0]
        for name, y in variants(x, i):
            conditions[name][signal_gate(y)] += 1
        for snr in (5, 20):
            noise = np.random.default_rng(i + 79).normal(size=len(x))
            scale = np.linalg.norm(x) / (np.linalg.norm(noise) * 10 ** (snr / 20))
            conditions[f"unseen_{snr}db"][signal_gate(x + noise * scale)] += 1
    report = {
        "development": conditions,
        "controls": {
            "quiet": signal_gate(np.zeros(48000, dtype="f")),
            "white_noise": signal_gate(
                np.random.default_rng(39).normal(0, 0.03, 48000).astype("f")
            ),
        },
    }
    Path("benchmark/local-guard.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)


if __name__ == "__main__":
    main()
