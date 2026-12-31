import asyncio
import base64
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
from notcensorship.config import LATEST_RELEASE_API, ollama_url
from notcensorship.providers.releases import Releases

CHAT = {"model": "m:1", "messages": [{"role": "user", "content": "Hi"}], "temperature": 0.2}
# Keeps Ollama from adding the model's own system prompt.
NO_PROMPT = {"role": "system", "content": ""}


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


def test_chat_streams_and_leaves_the_conversation_unchanged(client, fake):
    assert events(client.post("/api/chat", json=CHAT)) == [
        {"type": "token", "content": "", "thinking": "Hmm."},
        {"type": "token", "content": "Hello", "thinking": ""},
        {"type": "done", "tokens": 4, "seconds": 2.0, "reason": "stop", "truncated": False},
    ]
    # No added text and no rewriting.
    assert fake.requests == [
        {
            "model": "m:1",
            "messages": [NO_PROMPT, *CHAT["messages"]],
            "stream": True,
            "options": {"temperature": 0.2},
            "truncate": False,
        }
    ]


@pytest.mark.parametrize(
    ("change", "sent"),
    [
        ({"builtin_prompt": True}, CHAT["messages"]),
        (
            {"messages": [{"role": "system", "content": "Be brief."}, *CHAT["messages"]]},
            [{"role": "system", "content": "Be brief."}, *CHAT["messages"]],
        ),
    ],
)
def test_chat_adds_nothing_with_the_builtin_prompt_or_own_instructions(client, fake, change, sent):
    events(client.post("/api/chat", json={**CHAT, **change}))
    assert fake.requests[0]["messages"] == sent


def test_chat_sends_context_length_and_images(client, fake):
    image = base64.b64encode(b"\xff\xd8\xff fake jpeg").decode()
    message = {"role": "user", "content": "", "images": [image]}
    events(client.post("/api/chat", json={**CHAT, "messages": [message], "context_length": 8192}))
    assert fake.requests[0]["messages"] == [NO_PROMPT, message]
    assert fake.requests[0]["options"] == {"temperature": 0.2, "num_ctx": 8192}


def test_chat_says_when_older_messages_are_dropped(client, fake):
    answer = fake.chat

    def too_long_then_answer(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        fake.requests.append(body)
        if body.get("truncate") is False:
            error = "request (11331 tokens) exceeds the available context size (4096 tokens)"
            return httpx.Response(400, json={"error": error})
        return answer

    client.app.state.provider._client = httpx.AsyncClient(
        base_url="http://127.0.0.1:1", transport=httpx.MockTransport(too_long_then_answer)
    )
    assert events(client.post("/api/chat", json=CHAT))[-1]["truncated"] is True
    assert [r.get("truncate") for r in fake.requests] == [False, None]


def test_model_info(client, fake):
    fake.show = httpx.Response(
        200,
        json={
            "system": "Be careful.",
            "messages": [{"role": "user", "content": "Hey"}],
            "capabilities": ["completion", "vision"],
            "model_info": {"llama.context_length": 8192},
        },
    )
    assert client.get("/api/models/info", params={"model": "m:1"}).json() == {
        "system": "Be careful.",
        "messages": [{"role": "user", "content": "Hey"}],
        "vision": True,
        "context_length": 8192,
    }
    assert fake.requests == [{"model": "m:1"}]


def test_model_info_errors(client, fake):
    assert client.get("/api/models/info").status_code == 422
    assert client.get("/api/models/info", params={"model": "two words"}).status_code == 422
    fake.show = httpx.Response(404, json={"error": "model not found"})
    response = client.get("/api/models/info", params={"model": "gone"})
    assert (response.status_code, response.json()["error"]["code"]) == (400, "model_missing")


def test_delete_a_model(client, fake):
    assert client.post("/api/delete", json={"model": "m:1"}).json() == {"deleted": "m:1"}
    assert fake.requests == [{"model": "m:1"}]
    assert client.post("/api/delete", json={}).status_code == 422
    foreign = client.post(
        "/api/delete", json={"model": "m:1"}, headers={"Origin": "http://evil.example"}
    )
    assert foreign.status_code == 400
    assert len(fake.requests) == 1


def test_update_models_pulls_each_local_model(client, fake):
    fake.tags = [
        {"name": "m:1", "digest": "old"},
        {"name": "c:cloud", "remote_host": "https://example.com"},
    ]
    found = events(client.post("/api/models/update", json={}))
    assert found[-1] == {"type": "done", "checked": 1, "updated": [], "failed": []}
    assert found[0]["model"] == "m:1"
    assert fake.requests == [{"model": "m:1", "stream": True}]


def test_update_models_reports_what_could_not_be_checked(client, fake):
    fake.pull = httpx.Response(200, content=ndjson({"error": "file does not exist"}))
    done = events(client.post("/api/models/update", json={}))[-1]
    assert done["failed"] == [{"model": "m:1", "message": "Ollama: file does not exist"}]


@pytest.mark.parametrize(
    ("tag", "newer"), [("v99.0.0", True), (f"v{__version__}", False), ("v0.0.9", False)]
)
def test_update_check(fake, tag, newer):
    def github(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == LATEST_RELEASE_API
        return httpx.Response(200, json={"tag_name": tag})

    app = create_app(fake.provider(), releases=Releases(httpx.MockTransport(github)))
    with TestClient(app, base_url="http://127.0.0.1") as client:
        found = client.get("/api/update").json()
    assert (found["latest"], found["newer"]) == (tag[1:], newer)


@pytest.mark.parametrize(
    "reply", [httpx.Response(404), httpx.Response(200, json={"tag_name": "latest"})]
)
def test_update_check_failure(fake, reply):
    app = create_app(fake.provider(), releases=Releases(httpx.MockTransport(lambda _: reply)))
    with TestClient(app, base_url="http://127.0.0.1") as client:
        response = client.get("/api/update")
    assert (response.status_code, response.json()["error"]["code"]) == (503, "update_check_failed")


@pytest.mark.real
def test_real_ollama_leaves_out_the_builtin_prompt(client, fake, model):
    shown = httpx.post(f"{ollama_url()}/api/show", json={"model": model}, timeout=30).json()
    system = shown.get("system")
    if not system:
        pytest.skip(f"{model} has no built-in prompt")
    rendered = []
    for builtin_prompt in (False, True):
        fake.chat = httpx.Response(200, content=ndjson({"done": True}))
        client.post("/api/chat", json={**CHAT, "model": model, "builtin_prompt": builtin_prompt})
        # The real Ollama renders exactly what the app sends, without generating a reply.
        debug = {**fake.requests[-1], "stream": False, "_debug_render_only": True}
        reply = httpx.post(f"{ollama_url()}/api/chat", json=debug, timeout=600).json()
        rendered.append(reply["_debug_info"]["rendered_template"])
    assert system not in rendered[0]
    assert system in rendered[1]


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
        {"context_length": 100},
        {"messages": [{"role": "user", "content": "x", "images": ["not base64!"]}]},
        {"messages": [{"role": "user", "content": "x", "images": ["aGVsbG8="]}]},
        {"messages": [{"role": "user", "content": "x", "images": ["/9j/"] * 5}]},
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
    big = {**CHAT, "messages": [{"role": "user", "content": "x" * 25_000_001}]}
    assert client.post("/api/chat", json=big).json()["error"]["code"] == "too_large"
    # Only chats may be large, because only they carry images.
    large = client.post("/api/delete", json={"model": "x" * 1_000_001})
    assert large.json()["error"]["code"] == "too_large"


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
    # A cached page would survive an upgrade of the app.
    assert page.headers["Cache-Control"] == "no-cache"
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
