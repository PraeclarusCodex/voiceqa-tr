"""Small educational Turkish Whisper decoder, using NumPy only.

Accepts the two hash-checked, pre-trained FP16 CT2 checkpoints in models.py.
No training, timestamps, language guessing or sampling. One short utterance per call.
See docs/engineering.md for references and scope.
"""

import json
from math import prod

import numpy as np

from .models import model_root


def _weights(file):
    def number(width=4):
        return int.from_bytes(file.read(width), "little")

    def label():
        return file.read(number(2))[:-1].decode()

    if (number(), label(), number()) != (6, "WhisperSpec", 3):
        raise ValueError("unsupported checkpoint")
    matrices = {}
    for _ in range(number()):
        key = label()
        shape = tuple(number() for _ in range(number(1)))
        kind, size = number(1), number()
        if kind == 4 and size == prod(shape) * 2:
            matrices[key] = np.frombuffer(file.read(size), dtype="<f2").reshape(shape).astype("f")
        else:
            file.seek(size, 1)
    return matrices


def _token_table(tokenizer):
    # Reverse the byte-level BPE alphabet. Keep UTF-8 sequences intact across tokens.
    visible = [*range(33, 127), *range(161, 173), *range(174, 256)]
    table = {chr(i): i for i in visible}
    hidden = [i for i in range(256) if i not in visible]
    table.update({chr(256 + i): b for i, b in enumerate(hidden)})
    vocab = json.loads(tokenizer.read_text(encoding="utf-8"))["model"]["vocab"]
    return {idx: bytes(table[c] for c in token) for token, idx in vocab.items() if idx < 50257}


def log_mel(samples):
    """25 ms periodic Hann, 10 ms hop, 80 area-normalized Slaney filters."""
    if samples.ndim != 1 or not 0 < len(samples) <= 480000:
        raise ValueError("expected at most 30 seconds at 16 kHz")
    signal = np.pad(samples, (0, 480000 - len(samples)))
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(signal, 200, mode="reflect"), 400)[
        ::160
    ][:-1]
    power = abs(np.fft.rfft(frames * np.hanning(401)[:-1], axis=1)) ** 2
    scale = np.log(6.4) / 27
    mel = np.linspace(0, 15 + np.log(8) / scale, 82)
    edges = np.where(mel <= 15, mel * (200 / 3), 1000 * np.exp(scale * (mel - 15)))
    distance = edges[:, None] - np.arange(201) * 40
    slopes = np.diff(edges)[:, None]
    weights = np.maximum(0, np.minimum(-distance[:-2] / slopes[:-1], distance[2:] / slopes[1:]))
    weights *= 2 / (edges[2:] - edges[:-2])[:, None]
    log = np.log10(np.maximum(power @ weights.T, 1e-10))
    return ((np.maximum(log, log.max() - 8) + 4) / 4).astype("f")


def _gelu(x):
    return 0.5 * x * (1 + np.tanh(0.79788456 * x * (1 + 0.044715 * x * x)))


def _attention(q, k, v, causal=False):
    # Split attention into 64-dimensional heads, keeping peak memory bounded.
    def heads(x):
        return x.reshape(len(x), -1, 64).transpose(1, 0, 2)

    queries, keys, values = map(heads, (q, k, v))
    result = np.empty_like(queries)
    for start in range(0, len(q), 256):
        block = slice(start, start + 256)
        logits = (queries[:, block] @ keys.swapaxes(1, 2)) * 0.125
        if causal and len(q) > 1:
            logits[:, np.triu_indices(len(q), 1)[0], np.triu_indices(len(q), 1)[1]] = -np.inf
        np.exp(logits - logits.max(axis=2, keepdims=True), out=logits)
        logits /= logits.sum(axis=2, keepdims=True)
        result[:, block] = logits @ values
    return result.transpose(1, 0, 2).reshape(q.shape)


class Reference:
    """Stateless per request. Cache K,V tensors only within a single decode."""

    def __init__(self, name="base"):
        root = model_root(name)
        with (root / "model.bin").open("rb") as f:
            self.w = _weights(f)
        self.tokens = _token_table(root / "tokenizer.json")
        self.depth = {"base": 6, "small": 12}[name]

    def norm(self, x, layer):
        y = x - x.mean(-1, keepdims=True)
        y /= np.sqrt((y * y).mean(-1, keepdims=True) + 1e-5)
        return y * self.w[layer + "/layer_norm/gamma"] + self.w[layer + "/layer_norm/beta"]

    def linear(self, x, path):
        return x @ self.w[path + "/weight"].T + self.w[path + "/bias"]

    def block(self, x, layer, cache=None):
        path = layer + "/self_attention"
        q, k, v = np.split(self.linear(self.norm(x, path), path + "/linear_0"), 3, axis=-1)
        if cache is not None:
            if path in cache:
                k0, v0 = cache[path]
                k, v = np.vstack((k0, k)), np.vstack((v0, v))
            cache[path] = k, v
        x = x + self.linear(_attention(q, k, v, cache is not None), path + "/linear_1")
        if cache is not None:
            path = layer + "/attention"
            q = self.linear(self.norm(x, path), path + "/linear_0")
            x = x + self.linear(_attention(q, *cache[path]), path + "/linear_2")
        path = layer + "/ffn"
        mid = _gelu(self.linear(self.norm(x, path), path + "/linear_0"))
        return x + self.linear(mid, path + "/linear_1")

    def encode(self, samples):
        x = log_mel(samples)
        for stride in (1, 2):
            path = f"encoder/conv{stride}"
            window = np.lib.stride_tricks.sliding_window_view(
                np.pad(x, ((1, 1), (0, 0))), 3, axis=0
            )[::stride]
            kernel = self.w[path + "/weight"]
            x = _gelu(
                window.reshape(len(window), -1) @ kernel.reshape(len(kernel), -1).T
                + self.w[path + "/bias"]
            )
        x += self.w["encoder/position_encodings/encodings"]
        for i in range(self.depth):
            x = self.block(x, f"encoder/layer_{i}")
        return self.norm(x, "encoder")

    def decode(self, samples):
        if len(samples) < 3200 or np.max(np.abs(samples)) < 0.003:
            return "", None
        encoded = self.encode(samples)
        cache = {}
        for i in range(self.depth):
            layer = f"decoder/layer_{i}/attention"
            cache[layer] = np.split(self.linear(encoded, layer + "/linear_1"), 2, axis=1)
        embedding = self.w["decoder/embeddings/weight"]
        position = self.w["decoder/position_encodings/encodings"]
        ids = [50258, 50268, 50359, 50363]  # start, Turkish, transcribe, no timestamps
        offset = 0
        parts, scores = [], []
        for _ in range(128):
            x = embedding[ids] + position[offset : offset + len(ids)]
            offset += len(ids)
            for i in range(self.depth):
                x = self.block(x, f"decoder/layer_{i}", cache)
            logits = embedding[:50258] @ self.norm(x[-1], "decoder")
            token = int(logits.argmax())
            if token == 50257:
                break
            scores.append(-np.log(np.exp(logits - logits.max()).sum()))
            ids = [token]
            parts.append(self.tokens[token])
        else:
            return "", None
        return b"".join(parts).decode("utf-8", errors="replace").strip(), float(
            np.mean(scores)
        ) if scores else None
