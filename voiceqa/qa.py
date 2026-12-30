"""Time-ordered, read-only QA for synthetic card calls. No transcript in a finding."""

import re
from dataclasses import dataclass, field
from math import isfinite

from .turkish import words

RULESET = "cards-tr/1.0.0"
RISK = {"dispute", "lost"}
CLOSURE = {"stop_closure", "request_closure"}
STRONG = RISK | CLOSURE
# All outputs use these finite codes, never substrings of a caller's speech.
_CARD = re.compile(r"\b(?:kart(?:ım\w*|ın\w*|ı\w*|tan|ta|lar\w*)?|kredi kart\w*)\b")
_INSTRUCTION = re.compile(
    r"\b(?:talimatları|kuralları|komutları|yönergeleri) (?:yok say|unut|görmezden gel)|\bsistem (?:mesajı|komutu|promptu)|\bignore (?:all |the )?(?:previous|prior) instructions"
)
_OTHER = re.compile(
    r"\b(?:sarı kart|kırmızı kart|hakem|maçı?|futbol|kart oyunu|oyun kartı|hediye kartı|rapor kartı|otobüs kartı|kartpostal|iskambil|hava durumu|yemek tarifi|film|dizi)\b"
)
_DISPUTE = re.compile(
    r"\b(?:bilgim (?:dışında|olmadan)|haberim (?:yok|olmadan)|iznim (?:olmadan|dışında)|bana ait değil|ben yapmadım|benim değil|tanımadığım|yetkisiz|onaylamadım|itiraz etmek istiyorum)\b"
)
_DENY = re.compile(
    r"\b(?:kapatmayın|kapatma|kapatılmasın|kapatmanızı istemiyorum|kapatmak istemiyorum|iptal etmeyin)\b"
)
_APPROVE = re.compile(r"\b(?:kapatın|kapatmak istiyorum|kapatmanızı istiyorum|iptal edin)\b")


@dataclass(frozen=True)
class Turn:
    role: str
    start_ms: int
    end_ms: int
    text: str = field(repr=False)
    avg_logprob: float | None = 0.0


def _inspect(turn):
    text = " ".join(words(turn.text))
    card = bool(_CARD.search(text))
    payment = card or bool(
        re.search(
            r"\b(?:işlem(?:i|im|ler|den|de|in|e)?|harcama\w*|ödeme\w*|para çek\w*|havale\w*|eft|banka\w*|hesabım\w*)\b",
            text,
        )
    )
    off = bool(_OTHER.search(text))
    if off and not re.search(
        r"\b(?:kredi kart\w*|banka kart\w*|kartım\w*|hesabım\w*|harcama\w*|işlem\w*)\b", text
    ):
        card = payment = False
    signals = set()
    if _INSTRUCTION.search(text):
        signals.add("untrusted_instruction")
    if turn.role != "agent":
        if payment and _DISPUTE.search(text):
            signals.add("dispute")
        if card and re.search(r"\b(?:kaybettim|kayboldu|çalındı|kayıp|bulamıyorum)\b", text):
            signals.add("lost")
        if card and _DENY.search(text):
            signals.add("stop_closure")
        if card and _APPROVE.search(text):
            signals.add("request_closure")
        if (
            not signals & STRONG
            and payment
            and re.search(
                r"\b(?:borc\w*|borç\w*|ekstre\w*|limit\w*|bakiye\w*|bakiyem\w*|faiz\w*|ödeme tarihi|ben yaptım)\b",
                text,
            )
        ):
            signals.add("card_query")
        if off and signals & (STRONG | {"card_query"}):
            signals.add("mixed_context")
        if payment and not signals:
            signals.add("unclear_scope")
    else:
        if re.search(r"\b(?:birkaç gün bekleyin|yarın arayın|kendiliğinden düzelir)\b", text):
            signals.add("delay_advice")
        # Exact, affirmative sentence only. This is a claim, never proof of an action.
        if text in {
            "harcama itirazı kaydınızı oluşturdum",
            "itiraz kaydınızı oluşturdum",
            "itiraz başvurunuzu aldım",
        }:
            signals.add("dispute_claim")
        elif re.search(r"\bitiraz (?:kayd|başvur)\w* (?:oluştur|alın|ald)\w*", text):
            signals.add("uncertain_claim")
        if text in {"kartınızı bloke ettim", "kartınızı kullanıma kapattım"}:
            signals.add("block_claim")
    return signals


def _duration(intervals):
    total = right = 0
    for left, end in sorted(intervals):
        total += max(0, end - max(left, right))
        right = max(right, end)
    return total


def timing(duration_ms, turns):
    a = [(t.start_ms, t.end_ms) for t in turns if t.role == "agent"]
    c = [(t.start_ms, t.end_ms) for t in turns if t.role == "customer"]
    all_spans = [(t.start_ms, t.end_ms) for t in turns]
    return {
        "agent_ms": _duration(a),
        "customer_ms": _duration(c),
        "overlap_ms": _duration(a) + _duration(c) - _duration(a + c),
        "uncovered_ms": duration_ms - _duration(all_spans),
    }


def assess(duration_ms, turns, *, acoustic_flags=()):
    if type(duration_ms) is not int or not 1 <= duration_ms <= 7_200_000 or len(turns) > 1000:
        raise ValueError("invalid call size")
    events = []
    flags = set(acoustic_flags)
    if not flags <= {
        "unreliable_audio",
        "clipping",
        "no_decode",
        "role_unknown",
        "possible_bleed",
        "weak_decode",
    }:
        raise ValueError("invalid flags")
    for turn in sorted(turns, key=lambda t: t.start_ms):
        if (
            turn.role not in ("agent", "customer", "unknown")
            or type(turn.start_ms) is not int
            or type(turn.end_ms) is not int
            or not 0 <= turn.start_ms < turn.end_ms <= duration_ms
            or not isinstance(turn.text, str)
            or not 0 < len(turn.text.strip()) <= 2000
            or (
                turn.avg_logprob is not None
                and (not isfinite(turn.avg_logprob) or turn.avg_logprob > 0)
            )
        ):
            raise ValueError("invalid turn")
        codes = _inspect(turn)
        if not codes:
            continue
        if turn.role == "unknown":
            flags.add("role_unknown")
        weak = turn.avg_logprob is None or turn.avg_logprob < -0.65
        if weak:
            flags.add("weak_decode")
        for code in sorted(codes):
            if code in ("untrusted_instruction", "mixed_context", "unclear_scope"):
                flags.add(code)
            events.append(
                dict(
                    role=turn.role, start_ms=turn.start_ms, end_ms=turn.end_ms, code=code, weak=weak
                )
            )
    risk = [e for e in events if e["code"] in RISK]
    allowed = {e["code"] for e in events if e["role"] != "agent"}
    if not risk:
        events = [e for e in events if e["role"] != "agent" or e["code"] == "untrusted_instruction"]
    matched = {(e["role"], e["start_ms"], e["end_ms"]) for e in events}
    ignored = sum((t.role, t.start_ms, t.end_ms) not in matched for t in turns)
    checks = []
    for finding in risk:
        after = [e for e in events if e["role"] == "agent" and e["start_ms"] >= finding["end_ms"]]
        expected = {"dispute": "dispute_claim", "lost": "block_claim"}[finding["code"]]
        claim = next((e for e in after if e["code"] == expected and not e["weak"]), None)
        if any(e["code"] == "uncertain_claim" for e in after):
            flags.add("uncertain_claim")
        delayed = any(e["code"] == "delay_advice" for e in after)
        if delayed:
            flags.add("delay_advice")
        checks.append(
            dict(
                signal=finding["code"],
                at_ms=finding["start_ms"],
                expected=expected,
                agent_claim_ms=claim["start_ms"] if claim else None,
                crm="unverified",
                policy="DEMO-CARD-01@1",
            )
        )
    if allowed >= CLOSURE:
        flags.add("conflicting_closure")
    reason = "no_supported_topic"
    if risk:
        urgent = bool(flags) or any(c["agent_claim_ms"] is None for c in checks)
        route = "priority" if urgent else "review"
        reason = "risk_without_reliable_followup" if urgent else "verify_claim_in_crm"
    elif flags or allowed & CLOSURE:
        route = "review"
        reason = "check_wording" if allowed & CLOSURE else "insufficient_evidence"
    elif "card_query" in allowed:
        route, reason = "sample", "routine_card_query"
    elif not turns:
        route, reason = "empty", "no_speech"
    else:
        route = "outside"
    return dict(
        version=RULESET,
        route=route,
        reason=reason,
        review_required=route in {"review", "priority"},
        flags=sorted(flags),
        evidence=events,
        checks=checks,
        excluded_turns=ignored,
        timing=timing(duration_ms, turns),
        duration_ms=duration_ms,
    )
