import json
import socket
import threading
import time
from contextlib import contextmanager

import httpx
import pytest
import uvicorn

from notcensorship.providers.ollama import OllamaProvider


def ndjson(*items) -> bytes:
    return b"".join(json.dumps(item).encode() + b"\n" for item in items)


class FakeOllama:
    """HTTP-level test double. Set `chat` or `pull` to override the reply."""

    def __init__(self):
        self.requests: list[dict] = []
        self.tags: list[dict] = [{"name": "m:1", "size": 1}]
        self.chat = httpx.Response(
            200,
            content=ndjson(
                {"message": {"content": "", "thinking": "Hmm."}},
                {"message": {"content": "Hello"}},
                {
                    "message": {"content": ""},
                    "done": True,
                    "done_reason": "stop",
                    "eval_count": 4,
                    "eval_duration": 2_000_000_000,
                },
            ),
        )
        self.pull = httpx.Response(
            200,
            content=ndjson(
                {"status": "pulling abc", "completed": 5, "total": 10},
                {"status": "success"},
            ),
        )

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/version":
            return httpx.Response(200, json={"version": "test"})
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": self.tags})
        self.requests.append(json.loads(request.content))
        return self.chat if request.url.path == "/api/chat" else self.pull

    def provider(self) -> OllamaProvider:
        return OllamaProvider("http://127.0.0.1:1", httpx.MockTransport(self))


@contextmanager
def running(app):
    """Serve an app on a free loopback port in a background thread."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        if not thread.is_alive():
            pytest.fail("Server did not start")
        time.sleep(0.05)
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(10)


@pytest.fixture
def fake() -> FakeOllama:
    return FakeOllama()


@pytest.fixture
def serve():
    return running
