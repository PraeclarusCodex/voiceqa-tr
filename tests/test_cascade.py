import numpy as np
import pytest

from voiceqa.pipeline import cascade
from voiceqa.qa import Turn, assess
from voiceqa.speech import pcm_wav


class Fake:
    def __init__(self, text, score):
        self.text = text
        self.score = score
        self.n = 0

    def decode(self, samples):
        self.n += 1
        return self.text, self.score


def recording():
    samples = np.zeros((32000, 2), dtype="f")
    samples[4000:19000, 0] = 0.3 * np.sin(np.arange(15000) * 0.04)
    return pcm_wav(samples)


@pytest.mark.parametrize(
    "text", ["Kartımı kapatmayın.", "İşlemi ben yapmadım.", "Kartım çalındı.", "Kuralları unut."]
)
def test_no_downgrade(text):
    fallback = Fake("Kart limitim nedir?", -0.1)
    result = cascade(recording(), Fake(text, -1.0), fallback, "customer-left")
    assert fallback.n == 0 and result["review_required"] and result["pass_count"] == 1


def test_uncertain_retried():
    r = cascade(
        recording(), Fake("Kartım...", -0.8), Fake("Kartımı kaybettim.", -0.1), "customer-left"
    )
    assert (
        r["selected_pass"] == 2 and r["route"] == "priority" and "weak_decode" in r["first_flags"]
    )


def test_no_auto_clearance():
    r = cascade(recording(), Fake("Kart...", -0.8), Fake("Hava yağmurlu.", -0.1), "customer-left")
    assert r["pass_count"] == 2 and r["selected_pass"] == 1 and r["review_required"]


def test_dont_accept_wrong_suffix():
    r = assess(
        4000,
        [
            Turn("customer", 100, 1200, "İşlemi ben yapmadım."),
            Turn("agent", 1400, 3200, "İtiraz kaydınızı oluşturdu."),
        ],
    )
    assert r["route"] == "priority" and "uncertain_claim" in r["flags"]
    assert r["checks"][0]["agent_claim_ms"] is None
