"""A paired noise-suppression experiment, kept separate from default inference."""

import argparse
import json
import time
from pathlib import Path

import numpy as np

from voiceqa.pipeline import signal_gate
from voiceqa.speech import backend, read_wav, speak
from voiceqa.turkish import spoken, words

from .audio import CASES, critical_match, distance, summarize, variants


def suppress(x):
    # Square-root Hann analysis/synthesis with overlap-add. Approximate stationary noise
    # from a low temporal quantile. This assumption breaks for another speaker.
    frame = 512
    hop = 128
    padded = np.pad(x, (frame, frame))
    window = np.sqrt(np.hanning(frame + 1)[:-1])
    frames = np.lib.stride_tricks.sliding_window_view(padded, frame)[::hop]
    coeff = np.fft.rfft(frames * window)
    power = np.abs(coeff) ** 2
    floor = np.quantile(power[4:-4], 0.2, axis=0) / (-np.log(0.8))
    smooth = (power[:-2] + 2 * power[1:-1] + power[2:]) / 4
    ratio = np.pad(smooth, ((1, 1), (0, 0)), mode="edge") / (floor + 1e-12)
    gain = np.clip(1 - 2.2 / np.maximum(ratio, 0.01), 0.035, 1)
    restored = np.fft.irfft(coeff * gain) * window
    result = np.zeros_like(padded)
    for i, row in enumerate(restored):
        start = i * hop
        result[start : start + frame] += row * 0.5
    return result[frame:-frame]


def experiment(name):
    model = backend("reference", name)
    rows = []
    for i, (key, line, target) in enumerate(CASES):
        x = read_wav(speak(line))[0]
        noisy = dict(variants(x, i))["phone_noise"]
        ref = words(spoken(line))
        t = time.perf_counter()
        filtered = suppress(noisy)
        hyp, _ = model.decode(filtered)
        elapsed = time.perf_counter() - t
        rows.append(
            dict(
                case=key,
                words=len(ref),
                edits=distance(ref, words(hyp)),
                target=int(critical_match(target, hyp)),
                seconds=len(noisy) / 16000,
                compute=elapsed,
            )
        )
        print(key, rows[-1]["edits"], rows[-1]["target"], flush=True)
    controls = {
        k: signal_gate(v)
        for k, v in {
            "silence": np.zeros(48000, dtype="f"),
            "noise": np.random.default_rng(39).normal(0, 0.03, 48000).astype("f"),
        }.items()
    }
    result = {
        "model": name,
        "phone_noise_filtered": summarize(rows),
        "guard": controls,
        "rows": rows,
    }
    Path(f"benchmark/local-filter-{name}.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result["phone_noise_filtered"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--models", nargs="+", default=["base", "small"], choices=["base", "small"])
    for name in p.parse_args().models:
        experiment(name)
