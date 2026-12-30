"""Bounded local speech I/O. No microphone, remote inference or persistent spool."""

import io
import os
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

from .models import model_root
from .turkish import spoken

MAX_SECONDS = 30
MAX_BYTES = MAX_SECONDS * 24000 * 4 + 8192


def speak(text, voice=None):
    line = spoken(text)
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "speech.wav"
        if voice is not None:
            model = Path(voice).resolve(strict=True)
            if model.suffix != ".onnx" or not Path(str(model) + ".json").is_file():
                raise ValueError("expected local ONNX voice and configuration")
            cmd = [sys.executable, "-m", "piper_tts", "-m", str(model), "-f", str(output)]
        elif sys.platform == "darwin":
            cmd = [
                "/usr/bin/say",
                "-v",
                "Yelda",
                "-f",
                "-",
                "--file-format=WAVE",
                "--data-format=LEI16@16000",
                "-o",
                str(output),
            ]
        else:
            cmd = ["espeak-ng", "-v", "tr", "--stdin", "-w", str(output)]
        subprocess.run(
            cmd,
            input=(line + "\n").encode(),
            timeout=30,
            check=True,
            stderr=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            env={
                **{
                    k: os.environ[k]
                    for k in ("PATH", "HOME", "LANG", "TMPDIR", "SYSTEMROOT", "VIRTUAL_ENV")
                    if k in os.environ
                },
                "HF_HUB_OFFLINE": "1",
            },
        )
        with wave.open(str(output)) as f:
            if f.getnframes() == 0:
                raise ValueError("empty speech")
        return output.read_bytes()


def resample(x, rate):
    if rate == 16000:
        return x
    # These short clips are already band-limited at source. No reconstruction of lost detail.
    t = np.arange(len(x))
    return np.interp(np.arange(round(len(x) * 16000 / rate)) * (rate / 16000), t, x).astype("f")


def read_wav(payload):
    if not 44 <= len(payload) <= MAX_BYTES or payload[:4] != b"RIFF" or payload[8:12] != b"WAVE":
        raise ValueError("invalid WAV envelope")
    if int.from_bytes(payload[4:8], "little") + 8 != len(payload):
        raise ValueError("invalid length")
    try:
        with wave.open(io.BytesIO(payload)) as w:
            channels, width, rate, frames, comp, _ = w.getparams()
            if (
                channels not in (1, 2)
                or width != 2
                or rate not in (8000, 16000, 22050, 24000)
                or comp != "NONE"
                or not rate // 5 <= frames <= rate * MAX_SECONDS
            ):
                raise ValueError("unsupported WAV format or duration")
            data = w.readframes(frames)
    except (EOFError, wave.Error, OverflowError) as e:
        raise ValueError("bad WAV header") from e
    if len(data) != frames * channels * 2:
        raise ValueError("truncated PCM")
    samples = np.frombuffer(data, "<i2").reshape(-1, channels).astype("f") / 32768
    return [resample(x, rate) for x in samples.T]


def pcm_wav(signal, rate=16000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as f:
        f.setparams((1 if signal.ndim == 1 else signal.shape[1], 2, rate, 0, "NONE", ""))
        f.writeframes(np.rint(np.clip(signal, -1, 32767 / 32768) * 32768).astype("<i2").tobytes())
    return buf.getvalue()


class Faster:
    def __init__(self, name):
        from faster_whisper import WhisperModel

        self.model = WhisperModel(
            str(model_root(name)), device="cpu", compute_type="int8", local_files_only=True
        )

    def segments(self, x):
        result, _ = self.model.transcribe(
            x,
            language="tr",
            beam_size=3,
            temperature=0,
            condition_on_previous_text=False,
            word_timestamps=True,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 350},
        )
        for seg in result:
            if seg.text.strip():
                yield seg.start, seg.end, seg.text.strip(), seg.avg_logprob

    def decode(self, x):
        parts = list(self.segments(x))
        return " ".join(s[2] for s in parts), min((s[3] for s in parts), default=None)


def backend(engine, name):
    if engine == "faster":
        return Faster(name)
    if engine != "reference":
        raise ValueError("unknown engine")
    from .reference import Reference

    return Reference(name)
