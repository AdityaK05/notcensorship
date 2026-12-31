"""List, inspect, download, update and delete the models Ollama holds."""

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import APIRouter, Query, Request
from pydantic import Field

from ..providers.errors import ProviderError
from ..providers.ollama import OllamaProvider, is_remote, read_stream
from .schema import MODEL_NAME, Body
from .streams import NdjsonResponse, event, number

router = APIRouter()

_PART = r"[A-Za-z0-9][A-Za-z0-9_.-]*"
# Only the Ollama library and Hugging Face, so a request cannot point Ollama at another host.
PULL_NAME = (
    rf"^(?:(?:hf\.co|huggingface\.co)/{_PART}/{_PART}|(?:[A-Za-z0-9][A-Za-z0-9_-]*/)?{_PART})"
    rf"(?::{_PART})?$"
)


class PullRequest(Body):
    name: str = Field(max_length=200, pattern=PULL_NAME)


class DeleteRequest(Body):
    model: str = Field(pattern=MODEL_NAME)


class Nothing(Body):
    pass


def progress(data: dict, **extra) -> str:
    return event(
        "progress",
        **extra,
        status=str(data.get("status") or ""),
        completed=number(data.get("completed")),
        total=number(data.get("total")),
    )


async def pull_events(upstream) -> AsyncGenerator[str]:
    try:
        async for data in read_stream(upstream):
            if data.get("status") == "success":
                yield event("done")
                return
            yield progress(data)
        yield event("error", code="incomplete", message="The download ended early")
    except ProviderError as exc:
        yield event("error", code=exc.code, message=str(exc))


async def update_events(provider: OllamaProvider, names: list[str]) -> AsyncGenerator[str]:
    """Pull each model again; Ollama downloads only what its publisher has changed."""

    async def digests() -> dict:
        return {m["name"]: m.get("digest") for m in await provider.models()}

    try:
        before = await digests()
        failed = []
        for name in names:
            try:
                upstream = await provider.open_stream("/api/pull", {"model": name, "stream": True})
                try:
                    async for data in read_stream(upstream):
                        yield progress(data, model=name)
                finally:
                    await upstream.aclose()
            except ProviderError as exc:
                failed.append({"model": name, "message": str(exc)})
        after = await digests()
        updated = [name for name in names if after.get(name) != before.get(name)]
        yield event("done", checked=len(names), updated=updated, failed=failed)
    except ProviderError as exc:
        yield event("error", code=exc.code, message=str(exc))


@router.get("/api/models")
async def models(request: Request) -> list[dict]:
    found = await request.app.state.provider.models()
    return [{"name": m["name"], "size": m.get("size"), "remote": is_remote(m)} for m in found]


@router.get("/api/models/info")
async def info(request: Request, model: Annotated[str, Query(pattern=MODEL_NAME)]) -> dict:
    """What the model can do, and what Ollama adds to a chat on its own for it."""
    shown = await request.app.state.provider.show(model)
    messages, details = shown.get("messages"), shown.get("model_info")
    context = next(
        (
            value
            for key, value in (details if isinstance(details, dict) else {}).items()
            if key.endswith(".context_length") and isinstance(value, int)
        ),
        None,
    )
    return {
        "system": str(shown.get("system") or ""),
        "messages": [
            {"role": str(m.get("role", "")), "content": str(m.get("content", ""))}
            for m in (messages if isinstance(messages, list) else [])
            if isinstance(m, dict)
        ],
        "vision": "vision" in (shown.get("capabilities") or []),
        "context_length": context,
    }


@router.post("/api/pull")
async def pull(body: PullRequest, request: Request) -> NdjsonResponse:
    request.app.state.pull_limit.check()
    upstream = await request.app.state.provider.open_stream(
        "/api/pull", {"model": body.name, "stream": True}
    )
    return NdjsonResponse(pull_events(upstream), upstream)


@router.post("/api/models/update")
async def update(body: Nothing, request: Request) -> NdjsonResponse:
    request.app.state.pull_limit.check()
    provider = request.app.state.provider
    names = [m["name"] for m in await provider.models() if not is_remote(m)]
    return NdjsonResponse(update_events(provider, names))


@router.post("/api/delete")
async def delete(body: DeleteRequest, request: Request) -> dict:
    await request.app.state.provider.delete(body.model)
    return {"deleted": body.model}
