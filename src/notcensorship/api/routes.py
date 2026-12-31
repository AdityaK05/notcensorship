"""The endpoints behind the chat and settings pages."""

import json
from collections.abc import AsyncIterator
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from .. import __version__
from ..config import is_loopback
from ..providers.errors import ProviderError
from ..providers.ollama import is_remote, read_stream

router = APIRouter()

_PART = r"[A-Za-z0-9][A-Za-z0-9_.-]*"
# Only the Ollama library and Hugging Face, so a request cannot point Ollama at another host.
PULL_NAME = (
    rf"^(?:(?:hf\.co|huggingface\.co)/{_PART}/{_PART}|(?:[A-Za-z0-9][A-Za-z0-9_-]*/)?{_PART})"
    rf"(?::{_PART})?$"
)
MODEL_NAME = r"^\S{1,200}$"


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Message(Body):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=200_000)


class ChatRequest(Body):
    model: str = Field(pattern=MODEL_NAME)
    messages: list[Message] = Field(min_length=1, max_length=200)
    temperature: float = Field(default=0.7, ge=0, le=2)
    builtin_prompt: bool = False


class PullRequest(Body):
    name: str = Field(max_length=200, pattern=PULL_NAME)


class NdjsonResponse(StreamingResponse):
    """Closes the Ollama stream however the response ends, so Stop really stops the model."""

    def __init__(self, events: AsyncIterator[str], upstream):
        super().__init__(events, media_type="application/x-ndjson")
        self.upstream = upstream

    async def __call__(self, scope, receive, send):
        try:
            await super().__call__(scope, receive, send)
        finally:
            await self.upstream.aclose()


def event(kind: str, **fields) -> str:
    return json.dumps({"type": kind, **fields}) + "\n"


def number(value: object) -> int | None:
    return value if isinstance(value, int) else None


async def chat_events(upstream) -> AsyncIterator[str]:
    try:
        async for data in read_stream(upstream):
            message = data.get("message")
            message = message if isinstance(message, dict) else {}
            content = str(message.get("content") or "")
            thinking = str(message.get("thinking") or "")
            if content or thinking:
                yield event("token", content=content, thinking=thinking)
            if data.get("done"):
                nanos = number(data.get("eval_duration"))
                reason = data.get("done_reason")
                yield event(
                    "done",
                    tokens=number(data.get("eval_count")),
                    seconds=nanos / 1e9 if nanos else None,
                    reason=reason if isinstance(reason, str) else None,
                )
                return
        yield event("error", code="incomplete", message="The reply ended early")
    except ProviderError as exc:
        yield event("error", code=exc.code, message=str(exc))


async def pull_events(upstream) -> AsyncIterator[str]:
    try:
        async for data in read_stream(upstream):
            status = str(data.get("status") or "")
            if status == "success":
                yield event("done")
                return
            yield event(
                "progress",
                status=status,
                completed=number(data.get("completed")),
                total=number(data.get("total")),
            )
        yield event("error", code="incomplete", message="The download ended early")
    except ProviderError as exc:
        yield event("error", code=exc.code, message=str(exc))


@router.get("/health")
async def health(request: Request) -> dict:
    provider = request.app.state.provider
    ollama = {"reachable": False, "url": provider.url, "loopback": is_loopback(provider.url)}
    try:
        ollama["version"] = await provider.version()
        ollama["reachable"] = True
    except ProviderError as exc:
        ollama["error"] = str(exc)
    return {"status": "ok", "version": __version__, "ollama": ollama}


@router.get("/api/models")
async def models(request: Request) -> list[dict]:
    found = await request.app.state.provider.models()
    return [{"name": m["name"], "size": m.get("size"), "remote": is_remote(m)} for m in found]


@router.get("/api/models/builtin")
async def builtin(request: Request, model: Annotated[str, Query(pattern=MODEL_NAME)]) -> dict:
    """What Ollama can add to a chat on its own, as set in the model's Modelfile."""
    shown = await request.app.state.provider.show(model)
    messages = shown.get("messages")
    return {
        "system": str(shown.get("system") or ""),
        "messages": [
            {"role": str(m.get("role", "")), "content": str(m.get("content", ""))}
            for m in (messages if isinstance(messages, list) else [])
            if isinstance(m, dict)
        ],
    }


@router.post("/api/chat")
async def chat(body: ChatRequest, request: Request) -> NdjsonResponse:
    request.app.state.chat_limit.check()
    messages = [m.model_dump() for m in body.messages]
    # Ollama inserts the model's own system prompt unless the first message is a system one.
    if not body.builtin_prompt and messages[0]["role"] != "system":
        messages.insert(0, {"role": "system", "content": ""})
    payload = {
        "model": body.model,
        "messages": messages,
        "stream": True,
        "options": {"temperature": body.temperature},
    }
    upstream = await request.app.state.provider.open_stream("/api/chat", payload)
    return NdjsonResponse(chat_events(upstream), upstream)


@router.post("/api/pull")
async def pull(body: PullRequest, request: Request) -> NdjsonResponse:
    request.app.state.pull_limit.check()
    upstream = await request.app.state.provider.open_stream(
        "/api/pull", {"model": body.name, "stream": True}
    )
    return NdjsonResponse(pull_events(upstream), upstream)
