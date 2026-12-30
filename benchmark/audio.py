"""Run local speech through the same paired cases and publish aggregate errors."""

import argparse
import csv
import io
import json
import time
from pathlib import Path

import numpy as np

from voiceqa.models import MODELS
from voiceqa.speech import backend, pcm_wav, read_wav, speak
from voiceqa.turkish import spoken, words

CASES = [
    ("dispute", "Kartımda tanımadığım bir işlem var.", "tanımadığım"),
    ("denial", "Bu işlemi ben yapmadım.", "yapmadım"),
    ("affirm", "Bu işlemi ben yaptım.", "yaptım"),
    ("negative", "Kartımı kapatmayın.", "kapatmayın"),
    ("positive", "Kartımı kapatın.", "kapatın"),
    ("amount", "İşlem tutarı 15.000 TL.", "on beş bin"),
    ("other_amount", "İşlem tutarı 50.000 TL.", "elli bin"),
    ("fraction", "Kart borcunuz 12.450,75 TL.", "yetmiş beş kuruş"),
    ("policy", "Harcama itirazı kaydınızı oluşturdum.", "itirazı"),
    ("outside", "Bu akşam hangi takım maçı kazanır?", "maçı"),
    ("false_friend", "Hakem sarı kart gösterdi.", "sarı kart"),
    ("lost", "Kredi kartımı kaybettim.", "kaybettim"),
]


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        following = [i]
        for j, y in enumerate(b, 1):
            following.append(min(row[j] + 1, following[-1] + 1, row[j - 1] + (x != y)))
        row = following
    return row[-1]


def variants(x, seed):
    yield "clean", x
    # 8 kHz resampling with approximate 300-3400 Hz passband. No codec simulation.
    freq = np.fft.rfftfreq(len(x), 1 / 16000)
    tel = np.fft.irfft(np.fft.rfft(x) * ((freq >= 300) & (freq <= 3400)), n=len(x))[::2]
    yield "phone", read_wav(pcm_wav(tel, 8000))[0]
    noise = np.random.default_rng(seed).normal(size=len(tel))
    noise *= np.linalg.norm(tel) / (np.linalg.norm(noise) * 10 ** (10 / 20))
    yield "phone_noise", read_wav(pcm_wav(tel + noise, 8000))[0]


def critical_match(phrase, text):
    reference = words(phrase)
    result = words(text)
    return any(result[i : i + len(reference)] == reference for i in range(len(result)))


def summarize(rows):
    return {
        "clips": len(rows),
        "wer": round(sum(r["edits"] for r in rows) / sum(r["words"] for r in rows), 4),
        "target_exact": sum(r["target"] for r in rows),
        "audio_s": round(sum(r["seconds"] for r in rows), 2),
        "compute_s": round(sum(r["compute"] for r in rows), 2),
        "rtf": round(sum(r["compute"] for r in rows) / sum(r["seconds"] for r in rows), 3),
        "p95_s": round(float(np.percentile([r["compute"] for r in rows], 95)), 3),
    }


def run(engine, names, voice=None):
    clips = []
    for seed, (key, line, target) in enumerate(CASES):
        x = read_wav(speak(line, voice))[0]
        clips.extend(
            (key, mode, signal, words(spoken(line)), target) for mode, signal in variants(x, seed)
        )
    for name in names:
        t = time.perf_counter()
        model = backend(engine, name)
        load = time.perf_counter() - t
        rows = []
        for key, mode, x, ref, target in clips:
            t = time.perf_counter()
            text, _ = model.decode(x)
            elapsed = time.perf_counter() - t
            rows.append(
                dict(
                    case=key,
                    condition=mode,
                    words=len(ref),
                    edits=distance(ref, words(text)),
                    target=int(critical_match(target, text)),
                    seconds=len(x) / 16000,
                    compute=elapsed,
                )
            )
            print(key, mode, rows[-1]["target"], round(elapsed, 3), flush=True)
        control = {}
        for key, x in [
            ("silence", np.zeros(48000, dtype="f")),
            ("noise", np.random.default_rng(39).normal(0, 0.03, 48000).astype("f")),
        ]:
            control[key] = bool(model.decode(x)[0])
        report = dict(
            engine=engine,
            model=name,
            revision=MODELS[name][0],
            load_s=round(load, 2),
            nonempty_controls=control,
            conditions={
                m: summarize([r for r in rows if r["condition"] == m])
                for m in ("clean", "phone", "phone_noise")
            },
        )
        prefix = Path("benchmark") / f"local-{engine}-{name}"
        prefix.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        prefix.with_suffix(".csv").write_text(buf.getvalue())
        print(report, flush=True)
        del model


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", choices=["reference", "faster"], default="reference")
    parser.add_argument("--models", nargs="+", choices=MODELS, default=["base", "small"])
    parser.add_argument("--voice")
    args = parser.parse_args()
    run(args.engine, args.models, args.voice)
