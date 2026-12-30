import io
import os
import wave

import numpy as np
import pytest

from benchmark.audio import critical_match, distance
from benchmark.denoise import suppress
from voiceqa.models import model_root
from voiceqa.pipeline import activity_spans, analyse, signal_gate
from voiceqa.reference import _attention, log_mel
from voiceqa.speech import backend, pcm_wav, read_wav, speak


def pulse():
    x = np.zeros(32000, dtype="f")
    x[3200:11200] = 0.12 * np.sin(np.arange(8000) * 0.07)
    return x


class Stub:
    def segments(self, x):
        yield 0.05, 0.67, "Kartımı kaybettim", -0.3


class Forbidden:
    def decode(self, x):
        raise AssertionError("acoustic guard bypassed")


@pytest.mark.parametrize(
    ("x", "state"),
    [
        (np.zeros(48000), "quiet"),
        (np.ones(48000), "clipping"),
        (np.random.default_rng(39).normal(0, 0.03, 48000), "unreliable_audio"),
        (0.3 * np.sin(np.arange(32000) * 0.2), "unreliable_audio"),
    ],
)
def test_guard(x, state):
    assert signal_gate(x) == state
    out = analyse(pcm_wav(x), Forbidden())
    assert out["route"] == ("empty" if state == "quiet" else "review") and not out["evidence"]


def test_pulse():
    x = pulse()
    assert signal_gate(x) == "speech_candidate" and len(activity_spans(x)) == 1
    assert suppress(x).shape == x.shape


def test_layout():
    x = pulse()
    audio = pcm_wav(np.stack([x, np.zeros_like(x)], axis=1))
    result = analyse(audio, Stub(), "customer-left")
    assert result["route"] == "priority" and result["timing"]["customer_ms"] == 620
    assert analyse(audio, Stub(), "agent-left")["route"] == "outside"
    assert "role_unknown" in analyse(audio, Stub())["flags"]


def test_channel_bleed():
    x = pulse()
    r = analyse(pcm_wav(np.stack([x, x], axis=1)), Stub(), "customer-left")
    assert {"possible_bleed", "role_unknown"} <= set(r["flags"])


def test_mono():
    with pytest.raises(ValueError):
        analyse(pcm_wav(pulse()), Stub(), "agent-left")
    assert read_wav(pcm_wav(pulse()[::2], 8000))[0].shape == (32000,)


@pytest.mark.parametrize(
    "bad",
    [
        b"",
        b"RIFF" * 40,
        pcm_wav(pulse())[:-30],
        pcm_wav(np.zeros(4000), 44100),
        pcm_wav(np.zeros(16)),
        pcm_wav(np.zeros((8000, 3))),
        pcm_wav(np.zeros(16000 * 31)),
    ],
)
def test_bad_wav(bad):
    with pytest.raises(ValueError):
        read_wav(bad)


def test_pretend_16bit():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setparams((1, 1, 16000, 0, "NONE", ""))
        w.writeframes(bytes(5000))
    with pytest.raises(ValueError):
        read_wav(buf.getvalue())


def test_model_integrity(tmp_path, monkeypatch):
    from voiceqa.models import MODELS

    monkeypatch.setenv("HF_HUB_CACHE", str(tmp_path))
    root = tmp_path / "models--Systran--faster-whisper-base" / "snapshots" / MODELS["base"][0]
    root.mkdir(parents=True)
    (root / "model.bin").write_bytes(b"x")
    with pytest.raises(ValueError):
        model_root("base")


def test_spectrogram():
    mel = log_mel(np.zeros(32000, dtype="f"))
    assert mel.shape == (3000, 80) and np.allclose(mel, -1.5)


def test_causal_mask():
    q = np.ones((3, 128), dtype="f")
    v = np.repeat(np.array([[1.0], [3.0], [5.0]], dtype="f"), 128, axis=1)
    np.testing.assert_allclose(_attention(q, q, v, True)[:, 0], [1, 2, 3])


def test_error_count():
    assert distance(["ben", "yapmadım"], ["ben", "yaptım"]) == 1
    assert distance([], ["x", "y"]) == 2
    assert not critical_match("kapatın", "kapatmayın")
    assert critical_match("elli bin", "Tutar elli bin lira.")


@pytest.mark.speech
@pytest.mark.skipif(os.getenv("VOICEQA_SPEECH") != "1", reason="explicit local opt-in")
def test_local_speech():
    wav = speak("Kartımda tanımadığım bir işlem var.")
    result = analyse(wav, backend(os.getenv("VOICEQA_ENGINE", "reference"), "base"))
    assert result["route"] == "priority" and result["evidence"][0]["code"] == "dispute"
