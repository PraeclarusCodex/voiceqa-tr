import json
import secrets
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from voiceqa import api


@pytest.fixture
def client(monkeypatch):
    key = secrets.token_hex(32)
    monkeypatch.setenv("VOICEQA_TOKEN", key)
    with TestClient(
        api.create_app(), base_url="http://localhost", headers={"Authorization": "Bearer " + key}
    ) as c:
        yield c


def test_no_default_secret(monkeypatch):
    monkeypatch.delenv("VOICEQA_TOKEN", raising=False)
    with pytest.raises(RuntimeError):
        api.create_app()


def test_boundary(client):
    assert client.get("/health").json() == {"alive": True, "model_loaded": False}
    assert client.get("/health", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.get("/health", headers={"Origin": "https://other.invalid"}).status_code == 401
    assert client.get("/health", headers={"Host": "other.invalid"}).status_code == 400
    assert client.get("/docs").status_code == 404


def test_qa(client):
    data = json.loads(Path("examples/dispute.json").read_text())
    r = client.post("/v1/qa", json=data)
    assert r.status_code == 200 and r.json()["route"] == "priority"
    assert r.headers["cache-control"] == "no-store" and "Merhaba" not in r.text
    data["turns"][0]["role"] = "private-tag"
    r = client.post("/v1/qa", json=data)
    assert r.status_code == 422 and "private-tag" not in r.text


def test_bounds(client):
    assert client.post("/v1/qa", content="foo").status_code == 415
    assert client.post("/v1/qa", json={"text": "x" * 131073}).status_code == 413
    assert (
        client.post("/v1/audio", content=b"x", headers={"Content-Type": "audio/wav"}).status_code
        == 422
    )
    assert client.post("/v1/simulate/free-form").status_code == 404


def test_no_concurrent_inference(client, monkeypatch):
    ready = threading.Event()
    release = threading.Event()

    def synth(line):
        ready.set()
        assert release.wait(timeout=5)
        return b"pcm"

    monkeypatch.setattr(api, "speak", synth)
    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(client.post, "/v1/simulate/hold")
        try:
            assert ready.wait(timeout=5)
            assert client.post("/v1/simulate/amount").status_code == 429
        finally:
            release.set()
        assert future.result().content == b"pcm"
