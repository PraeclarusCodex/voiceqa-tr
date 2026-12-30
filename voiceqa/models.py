"""Explicit fetch step. Inference never resolves a floating revision or downloads code."""

import hashlib
import os
from pathlib import Path

MODELS = {
    "base": (
        "ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66",
        "d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9",
        "56a6d8110d311f19c8f0471e562832c7527f146b567275bfca59fcf7c184da9a",
    ),
    "small": (
        "536b0662742c02347bc0e980a01041f333bce120",
        "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671",
        "b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828",
    ),
}


def manifest(name):
    revision, weights, config = MODELS[name]
    return revision, {
        "model.bin": weights,
        "config.json": config,
        "tokenizer.json": "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab",
        "vocabulary.txt": "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913",
    }


def model_root(name, download=False):
    rev, files = manifest(name)
    default = Path(os.getenv("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub"
    cache = Path(os.getenv("HF_HUB_CACHE", default))
    root = cache / f"models--Systran--faster-whisper-{name}" / "snapshots" / rev
    if download:
        from huggingface_hub import snapshot_download

        root = Path(
            snapshot_download(
                repo_id=f"Systran/faster-whisper-{name}",
                revision=rev,
                allow_patterns=list(files),
                cache_dir=cache,
            )
        )
    for filename, expected in files.items():
        with (root / filename).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != expected:
                raise ValueError("model checksum mismatch")
    return root
