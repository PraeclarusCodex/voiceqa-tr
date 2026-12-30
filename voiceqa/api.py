"""Single-worker loopback pilot. Use a private gateway before any network deployment."""

import os
import secrets
import threading
from functools import lru_cache

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .contracts import MAX_JSON, from_json
from .pipeline import analyse_channels
from .speech import MAX_BYTES, backend, read_wav, speak

LINES = {
    "dispute": "Kartımda tanımadığım bir işlem var.",
    "hold": "Kartımı kapatmayın.",
    "amount": "Kart borcunuz 12.450,75 TL.",
}


def create_app():
    token = os.environ.get("VOICEQA_TOKEN", "")
    if len(token) < 32 or not token.isascii() or not token.isprintable() or " " in token:
        raise RuntimeError("configure a random VOICEQA_TOKEN (32+ ASCII characters)")
    name = os.getenv("VOICEQA_MODEL", "base")
    engine = os.getenv("VOICEQA_ENGINE", "reference")
    if name not in ("base", "small") or engine not in ("reference", "faster"):
        raise RuntimeError("unknown speech configuration")
    lock = threading.BoundedSemaphore(1)
    api = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    api.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @lru_cache(maxsize=1)
    def model():
        return backend(engine, name)

    @api.middleware("http")
    async def boundary(request, call_next):
        auth = request.headers.getlist("authorization")
        if (
            request.headers.get("origin")
            or len(auth) != 1
            or not secrets.compare_digest(
                auth[0].encode("utf-8"), ("Bearer " + token).encode("ascii")
            )
        ):
            return Response(status_code=401)
        try:
            response = await call_next(request)
        except Exception:
            return Response(status_code=503)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @api.exception_handler(422)
    async def bad_request(request, exc):
        return Response(status_code=422)

    async def payload(request, mime, limit):
        if (
            request.headers.get("content-type", "").split(";")[0] != mime
            or "content-encoding" in request.headers
        ):
            return Response(status_code=415)
        data = bytearray()
        async for chunk in request.stream():
            if len(data) + len(chunk) > limit:
                return Response(status_code=413)
            data.extend(chunk)
        return bytes(data)

    def process(data, layout):
        try:
            channels = read_wav(data)
            if len(channels) == 1 and layout != "unknown":
                raise ValueError("mono layout")
        except (ValueError, TypeError, OverflowError):
            return Response(status_code=422)
        result = analyse_channels(channels, model(), layout)
        return JSONResponse({**result, "engine": engine, "model": name})

    async def exclusive(fn, *args):
        if not lock.acquire(blocking=False):
            return Response(status_code=429, headers={"Retry-After": "5"})
        try:
            return await run_in_threadpool(fn, *args)
        finally:
            lock.release()

    @api.get("/health")
    def health():
        return {"alive": True, "model_loaded": bool(model.cache_info().currsize)}

    @api.post("/v1/qa")
    async def qa(request: Request):
        body = await payload(request, "application/json", MAX_JSON)
        if isinstance(body, Response):
            return body
        try:
            return from_json(body)
        except (ValueError, RecursionError, TypeError, OverflowError):
            return Response(status_code=422)

    @api.post("/v1/audio")
    async def audio(request: Request):
        layout = request.headers.get("x-channel-layout", "unknown")
        if layout not in ("unknown", "agent-left", "customer-left"):
            return Response(status_code=422)
        body = await payload(request, "audio/wav", MAX_BYTES)
        if isinstance(body, Response):
            return body
        return await exclusive(process, body, layout)

    @api.post("/v1/simulate/{preset}")
    async def simulate(preset: str):
        if preset not in LINES:
            return Response(status_code=404)
        return await exclusive(lambda: Response(speak(LINES[preset]), media_type="audio/wav"))

    return api
