"""First pass over bounded PCM clips. A coarse signal guard is not speaker isolation."""

import numpy as np

from .qa import Turn, assess
from .speech import read_wav


def signal_gate(x):
    frames = x[: len(x) // 320 * 320].reshape(-1, 320)
    levels = np.sqrt(np.mean(frames * frames, axis=1))
    if levels.max() < 0.003:
        return "quiet"
    if np.mean(np.abs(x) > 0.995) > 0.015:
        return "clipping"
    # Stationary noise, DC and continuous tones should not be transcribed.
    lo, hi = np.percentile(levels, [10, 99])
    # Dynamic range proxy, not an SNR estimator. Calibrated on the development set.
    if np.mean(levels**2) < 20 * lo**2:
        return "unreliable_audio"
    if hi < max(lo * 1.9, 0.005) or (levels > 0.006).sum() < 5:
        return "unreliable_audio"
    return "speech_candidate"


def activity_spans(x):
    """Coarse 20 ms energy boundaries, bridging pauses up to 600 ms."""
    frames = x[: len(x) // 320 * 320].reshape(-1, 320)
    rms = np.sqrt(np.mean(frames**2, axis=1))
    active = np.flatnonzero(rms > max(0.004, np.percentile(rms, 10) * 2))
    if not len(active):
        return []
    groups = np.split(active, np.flatnonzero(np.diff(active) > 30) + 1)
    return [
        (max(0, int(g[0]) - 4) * 320, min(len(x), (int(g[-1]) + 6) * 320))
        for g in groups
        if len(g) >= 5
    ]


def decode_channels(channels, model, layout):
    if layout not in {"unknown", "customer-left", "agent-left"}:
        raise ValueError("invalid layout")
    if len(channels) == 1 and layout != "unknown":
        raise ValueError("mono cannot establish two roles")
    roles = {
        "customer-left": ("customer", "agent"),
        "agent-left": ("agent", "customer"),
        "unknown": ("unknown", "unknown"),
    }[layout]
    duration = round(len(channels[0]) / 16)
    flags = set()
    turns = []
    if len(channels) == 2:
        left, right = channels
        scale = np.linalg.norm(left) * np.linalg.norm(right)
        if scale and abs(float(left @ right)) / scale > 0.95:
            flags.add("possible_bleed")
            roles = ("unknown", "unknown")
    for x, role in zip(channels, roles[: len(channels)], strict=True):
        guard = signal_gate(x)
        if guard == "quiet":
            continue
        if guard != "speech_candidate":
            flags.add(guard)
            continue
        before = len(turns)
        if hasattr(model, "segments"):
            for start, end, text, score in model.segments(x):
                a, b = max(0, round(start * 1000)), min(duration, round(end * 1000))
                if b > a:
                    turns.append(Turn(role, a, b, text, score))
        else:
            spans = activity_spans(x)
            if len(spans) > 5:
                flags.add("unreliable_audio")
                continue
            for left_idx, right_idx in spans:
                text, score = model.decode(x[left_idx:right_idx])
                if text:
                    turns.append(
                        Turn(role, round(left_idx / 16), round(right_idx / 16), text, score)
                    )
                else:
                    flags.add("no_decode")
        if before == len(turns):
            flags.add("no_decode")
        if any(t.avg_logprob is None or t.avg_logprob < -0.65 for t in turns[before:]):
            flags.add("weak_decode")
    return duration, turns, flags


def analyse(payload, model, layout="unknown"):
    return analyse_channels(read_wav(payload), model, layout)


def analyse_channels(channels, model, layout):
    duration, turns, flags = decode_channels(channels, model, layout)
    result = assess(duration, turns, acoustic_flags=flags)
    if not hasattr(model, "segments"):
        result["alignment"] = "energy_window"
    else:
        result["alignment"] = "asr_segment"
    return result


def cascade(payload, first_model, second_model, layout="unknown"):
    """Retry uncertain lexical evidence once. Never overrule an observed risk or consent cue."""
    channels = read_wav(payload)
    first = analyse_channels(channels, first_model, layout)
    flags = set(first["flags"])
    protected = {"dispute", "lost", "stop_closure", "request_closure", "untrusted_instruction"}
    codes = {e["code"] for e in first["evidence"]}
    may_retry = bool(flags & {"no_decode", "weak_decode", "unclear_scope"})
    if (
        not may_retry
        or codes & protected
        or flags & {"unreliable_audio", "clipping", "possible_bleed", "mixed_context"}
    ):
        return {**first, "pass_count": 1, "selected_pass": 1}
    second = analyse_channels(channels, second_model, layout)
    # Only promote concrete evidence. A second guess cannot turn uncertainty into clearance.
    new_codes = {e["code"] for e in second["evidence"]}
    use_new = bool(new_codes & protected) and second["review_required"]
    chosen = second if use_new else first
    return {
        **chosen,
        "pass_count": 2,
        "selected_pass": 2 if use_new else 1,
        "first_flags": first["flags"],
        "second_flags": second["flags"],
    }
