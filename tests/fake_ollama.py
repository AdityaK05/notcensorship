"""A stand-in for Ollama's HTTP API, so the whole app can be tested without a model. Tests only."""

import json
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT_CONTEXT = 4096


def installed(digest: str, *, vision: bool = False) -> dict:
    return {"size": 1_000_000_000, "digest": digest * 64, "vision": vision}


class State:
    def __init__(self):
        self.models = {"tiny:1b": installed("a"), "eyes:1b": installed("e", vision=True)}
        # What a model becomes when it is pulled again.
        self.newer = {"tiny:1b": "b" * 64}
        self.chats: list[dict] = []


class Handler(BaseHTTPRequestHandler):
    state: State

    def log_message(self, *args):
        pass

    def reply(self, status: int, data: dict):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def stream(self, items, delay: float = 0):
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()
        try:
            for item in items:
                self.wfile.write(json.dumps(item).encode() + b"\n")
                self.wfile.flush()
                time.sleep(delay)
        except OSError:
            pass  # The app stopped reading, as it does for Stop.

    def body(self) -> dict:
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")

    def do_GET(self):
        if self.path == "/api/version":
            return self.reply(200, {"version": "fake"})
        models = [
            {"name": name, "size": m["size"], "digest": m["digest"]}
            for name, m in self.state.models.items()
        ]
        self.reply(200, {"models": models})

    def do_DELETE(self):
        if self.state.models.pop(self.body()["model"], None) is None:
            return self.reply(404, {"error": "model not found"})
        self.reply(200, {})

    def do_POST(self):
        data = self.body()
        if self.path == "/api/pull":
            return self.pull(data["model"])
        model = self.state.models.get(data["model"])
        if model is None:
            return self.reply(404, {"error": "model not found"})
        if self.path == "/api/show":
            capabilities = ["completion", "vision"] if model["vision"] else ["completion"]
            return self.reply(
                200,
                {
                    "system": "Be careful.",
                    "capabilities": capabilities,
                    "model_info": {"fake.context_length": 32768},
                },
            )
        self.chat(data)

    def pull(self, name: str):
        if name.startswith("custom"):
            return self.stream([{"error": "pull model manifest: file does not exist"}])
        model = self.state.models.setdefault(name, installed("c"))
        model["digest"] = self.state.newer.get(name, model["digest"])
        self.stream(
            [{"status": "pulling fake", "completed": 1, "total": 2}, {"status": "success"}], 0.2
        )

    def chat(self, data: dict):
        self.state.chats.append(data)
        messages = data["messages"]
        tokens = sum(len(m["content"]) for m in messages) // 4
        context = data.get("options", {}).get("num_ctx", DEFAULT_CONTEXT)
        if tokens > context and data.get("truncate") is False:
            message = (
                f"request ({tokens} tokens) exceeds the available context size ({context} tokens)"
            )
            return self.reply(400, {"error": message})
        last = messages[-1]
        text = last["content"]
        if "slowly" in text:
            words, delay = [f"{n}\n" for n in range(1, 400)], 0.05
        else:
            seen = f" I see {len(last['images'])} image(s)." if last.get("images") else ""
            words, delay = ["You said: ", text[-200:], seen], 0
        items = [{"message": {"content": word}} for word in words]
        items.append(
            {
                "message": {"content": ""},
                "done": True,
                "done_reason": "stop",
                "eval_count": len(words),
                "eval_duration": 1_000_000_000,
            }
        )
        self.stream(items, delay)


@contextmanager
def fake_ollama():
    """Serve on a free loopback port; yields the URL and the state for assertions."""
    state = State()
    handler = type("BoundHandler", (Handler,), {"state": state})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", state
    finally:
        server.shutdown()
        server.server_close()
