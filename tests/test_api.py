import asyncio
import json
import socket
import threading

import httpx
import pytest
from conftest import ndjson
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from notcensorship import __version__
from notcensorship.api.main import create_app
from notcensorship.api.security import RateLimit
from notcensorship.cli import app as cli

CHAT = {"model": "m:1", "messages": [{"role": "user", "content": "Hi"}], "temperature": 0.2}


@pytest.fixture
def client(fake, tmp_path):
    (tmp_path / "index.html").write_text("<title>!Censorship</title>", encoding="utf-8")
    with TestClient(create_app(fake.provider(), tmp_path), base_url="http://127.0.0.1") as found:
        yield found


def events(response) -> list[dict]:
    assert response.status_code == 200, response.text
    return [json.loads(line) for line in response.text.splitlines()]


def test_health_and_models(client, fake):
    assert client.get("/health").json()["ollama"]["version"] == "test"
    fake.tags.append({"name": "c:cloud", "size": 1, "remote_host": "https://example.com"})
    assert [m["remote"] for m in client.get("/api/models").json()] == [False, True]


def test_chat_streams_and_forwards_the_conversation_unchanged(client, fake):
    assert events(client.post("/api/chat", json=CHAT)) == [
        {"type": "token", "content": "", "thinking": "Hmm."},
        {"type": "token", "content": "Hello", "thinking": ""},
        {"type": "done", "tokens": 4, "seconds": 2.0, "reason": "stop"},
    ]
    # No added system prompt, no rewriting.
    assert fake.requests == [
        {
            "model": "m:1",
            "messages": CHAT["messages"],
            "stream": True,
            "options": {"temperature": 0.2},
        }
    ]


@pytest.mark.parametrize(
    ("reply", "code"),
    [
        (ndjson({"message": {"content": "a"}}, {"error": "out of memory"}), "provider_error"),
        (ndjson({"message": {"content": "a"}}), "incomplete"),
        (b"not json\n", "malformed_reply"),
    ],
)
def test_chat_failures_after_the_stream_started(client, fake, reply, code):
    fake.chat = httpx.Response(200, content=reply)
    assert events(client.post("/api/chat", json=CHAT))[-1]["code"] == code


def test_chat_failures_before_the_stream_starts(client, fake):
    fake.chat = httpx.Response(404, json={"error": "model not found"})
    response = client.post("/api/chat", json=CHAT)
    assert (response.status_code, response.json()["error"]["code"]) == (400, "model_missing")
    fake.chat = httpx.Response(500, json={"error": "model requires more system memory"})
    response = client.post("/api/chat", json=CHAT)
    assert response.status_code == 503
    assert "more system memory" in response.json()["error"]["message"]


def test_ollama_down(fake):
    def refuse(request):
        raise httpx.ConnectError("refused", request=request)

    provider = fake.provider()
    provider._client = httpx.AsyncClient(
        base_url=provider.url, transport=httpx.MockTransport(refuse)
    )
    with TestClient(create_app(provider), base_url="http://127.0.0.1") as client:
        assert client.get("/health").json()["ollama"]["reachable"] is False
        response = client.post("/api/chat", json=CHAT)
        assert (response.status_code, response.json()["error"]["code"]) == (503, "unreachable")


@pytest.mark.parametrize(
    "change",
    [
        {"extra": 1},
        {"model": "two words"},
        {"messages": []},
        {"messages": [{"role": "tool", "content": "x"}]},
        {"messages": [{"role": "user", "content": ""}]},
        {"temperature": 3},
    ],
)
def test_chat_validation(client, fake, change):
    assert client.post("/api/chat", json={**CHAT, **change}).status_code == 422
    assert fake.requests == []


@pytest.mark.parametrize(
    "name",
    ["qwen3:0.6b", "llama3.2", "someone/model:q4", "hf.co/user/repo-GGUF:Q4_K_M"],
)
def test_pull_accepts_library_and_hugging_face_names(client, fake, name):
    assert events(client.post("/api/pull", json={"name": name})) == [
        {"type": "progress", "status": "pulling abc", "completed": 5, "total": 10},
        {"type": "done"},
    ]
    assert fake.requests == [{"model": name, "stream": True}]


@pytest.mark.parametrize(
    "name",
    [
        "evil.example.com/model",
        "evil.example.com/ns/model",
        "localhost:5000/model",
        "http://example.com/model",
        "../model",
        "a b",
        "",
    ],
)
def test_pull_rejects_other_hosts(client, fake, name):
    assert client.post("/api/pull", json={"name": name}).status_code == 422
    assert fake.requests == []


def test_request_checks(client):
    assert client.get("/health", headers={"Host": "evil.example"}).status_code == 400
    foreign = client.post("/api/chat", json=CHAT, headers={"Origin": "http://evil.example"})
    assert foreign.json()["error"]["code"] == "bad_origin"
    plain = client.post("/api/chat", content="{}", headers={"Content-Type": "text/plain"})
    assert plain.json()["error"]["code"] == "bad_content_type"
    big = {**CHAT, "messages": [{"role": "user", "content": "x" * 1_000_001}]}
    assert client.post("/api/chat", json=big).json()["error"]["code"] == "too_large"


def test_rate_limit(client):
    client.app.state.chat_limit = RateLimit(limit=1)
    assert client.post("/api/chat", json=CHAT).status_code == 200
    limited = client.post("/api/chat", json=CHAT)
    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) > 0


def test_static_page_and_security_headers(client):
    page = client.get("/")
    assert "!Censorship" in page.text
    assert "frame-ancestors 'none'" in page.headers["Content-Security-Policy"]
    assert client.get("/api/models").headers["Cache-Control"] == "no-store"
    assert client.get("/%2e%2e/%2e%2e/pyproject.toml").status_code == 404


def test_unexpected_errors_keep_security_headers(fake):
    async def boom():
        raise RuntimeError("secret detail")

    provider = fake.provider()
    provider.models = boom
    app = create_app(provider)
    with TestClient(app, base_url="http://127.0.0.1", raise_server_exceptions=False) as client:
        response = client.get("/api/models")
    assert response.status_code == 500
    assert "secret" not in response.text
    assert response.headers["X-Frame-Options"] == "DENY"


def test_closing_the_browser_request_stops_ollama(fake, serve):
    closed = threading.Event()

    class Endless(httpx.AsyncByteStream):
        async def __aiter__(self):
            while True:
                yield ndjson({"message": {"content": "x"}})
                await asyncio.sleep(0.02)

        async def aclose(self):
            closed.set()

    fake.chat = httpx.Response(200, stream=Endless())
    with serve(create_app(fake.provider())) as url:
        with httpx.stream("POST", f"{url}/api/chat", json=CHAT, timeout=10) as response:
            assert next(response.iter_lines())
        assert closed.wait(10), "the Ollama stream was left open"


def test_version():
    result = CliRunner().invoke(cli, ["--version"])
    assert (result.exit_code, result.output) == (0, f"notcensorship {__version__}\n")


def test_busy_port():
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        result = CliRunner().invoke(cli, ["--port", str(taken.getsockname()[1]), "--no-browser"])
    assert result.exit_code == 1
    assert "in use" in result.output
