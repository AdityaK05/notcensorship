"""Host, Origin, content type, size and rate checks for the unauthenticated local API."""

import math
import threading
import time
from collections import deque
from urllib.parse import urlsplit

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse

MAX_BODY = 1_000_000
ALLOWED_HOSTS = {"127.0.0.1", "localhost"}
UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}
HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; object-src 'none'; base-uri 'none'; "
        "frame-ancestors 'none'; form-action 'self'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), geolocation=(), microphone=(), payment=(), usb=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
}


class TooMany(Exception):
    def __init__(self, wait: int):
        self.wait = wait


class RateLimit:
    def __init__(self, limit: int = 30, window: float = 60):
        self.limit, self.window = limit, window
        self._hits: deque[float] = deque()
        self._lock = threading.Lock()

    def check(self) -> None:
        with self._lock:
            now = time.monotonic()
            while self._hits and now - self._hits[0] >= self.window:
                self._hits.popleft()
            if len(self._hits) >= self.limit:
                raise TooMany(math.ceil(self.window - (now - self._hits[0])))
            self._hits.append(now)


def error_response(status: int, code: str, message: str, details: object = None) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message, "details": details}}, status)


def host_name(host: str) -> str | None:
    if "@" in host:
        return None
    try:
        return urlsplit(f"//{host}").hostname
    except ValueError:
        return None


class SecurityMiddleware:
    def __init__(self, app, dev_origin: str | None = None):
        self.app = app
        self.dev_origin = dev_origin

    async def __call__(self, scope, receive, send):
        if scope["type"] == "lifespan":
            return await self.app(scope, receive, send)
        if scope["type"] != "http":
            return await send({"type": "websocket.close", "code": 1008})

        async def send_secured(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers.update(HEADERS)
                if scope["path"].startswith(("/api", "/health")):
                    headers["Cache-Control"] = "no-store"
            await send(message)

        async def reject(code: str, message: str):
            await error_response(400, code, message)(scope, receive, send_secured)

        headers = Headers(scope=scope)
        host = headers.get("host", "")
        if host_name(host) not in ALLOWED_HOSTS:
            return await reject("bad_host", "Host header is not allowed")
        if scope["method"] in UNSAFE:
            origin = headers.get("origin")
            if origin is not None and origin not in (f"http://{host}", self.dev_origin):
                return await reject("bad_origin", "Origin is not allowed")
            content_type = headers.get("content-type", "").split(";")[0].strip().lower()
            if content_type != "application/json":
                return await reject("bad_content_type", "Content-Type must be application/json")

        # Count the bytes received: Content-Length can be absent or wrong.
        body = bytearray()
        more = True
        while more:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body += message.get("body", b"")
            more = message.get("more_body", False)
            if len(body) > MAX_BODY:
                return await reject("too_large", "Request body exceeds 1 MB")

        replayed = False

        async def replay():
            nonlocal replayed
            if replayed:
                return await receive()
            replayed = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send_secured)
