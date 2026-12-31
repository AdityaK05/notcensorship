"""Send a conversation to the model and stream the reply."""

import base64
import binascii
from collections.abc import AsyncGenerator
from typing import Annotated, Literal

from fastapi import APIRouter, Request
from pydantic import AfterValidator, Field, model_validator

from ..providers.errors import ContextTooSmall, ProviderError
from ..providers.ollama import read_stream
from .schema import MODEL_NAME, Body
from .streams import NdjsonResponse, event, number

router = APIRouter()

MAX_IMAGE_BYTES = 5_000_000
IMAGE_SIGNATURES = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")


def check_image(data: str) -> str:
    try:
        raw = base64.b64decode(data, validate=True)
    except binascii.Error:
        raw = b""
    if not raw.startswith(IMAGE_SIGNATURES) or len(raw) > MAX_IMAGE_BYTES:
        raise ValueError("Images must be PNG or JPEG, at most 5 MB each")
    return data


class Message(Body):
    role: Literal["system", "user", "assistant"]
    content: str = Field(max_length=200_000)
    images: list[Annotated[str, AfterValidator(check_image)]] = Field(default=[], max_length=4)

    @model_validator(mode="after")
    def not_empty(self):
        if not self.content and not self.images:
            raise ValueError("A message needs text or an image")
        return self


class ChatRequest(Body):
    model: str = Field(pattern=MODEL_NAME)
    messages: list[Message] = Field(min_length=1, max_length=200)
    temperature: float = Field(default=0.7, ge=0, le=2)
    builtin_prompt: bool = False
    context_length: int | None = Field(default=None, ge=2048, le=1_048_576)


async def chat_events(upstream, truncated: bool) -> AsyncGenerator[str]:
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
                    truncated=truncated,
                )
                return
        yield event("error", code="incomplete", message="The reply ended early")
    except ProviderError as exc:
        yield event("error", code=exc.code, message=str(exc))


@router.post("/api/chat")
async def chat(body: ChatRequest, request: Request) -> NdjsonResponse:
    request.app.state.chat_limit.check()
    messages = [m.model_dump(exclude=None if m.images else {"images"}) for m in body.messages]
    # Ollama inserts the model's own system prompt unless the first message is a system one.
    if not body.builtin_prompt and messages[0]["role"] != "system":
        messages.insert(0, {"role": "system", "content": ""})
    options: dict = {"temperature": body.temperature}
    if body.context_length:
        options["num_ctx"] = body.context_length
    payload = {"model": body.model, "messages": messages, "stream": True, "options": options}

    provider = request.app.state.provider
    truncated = False
    try:
        # Asking without truncation first is how the app learns that messages will be dropped.
        upstream = await provider.open_stream("/api/chat", {**payload, "truncate": False})
    except ContextTooSmall:
        truncated = True
        upstream = await provider.open_stream("/api/chat", payload)
    return NdjsonResponse(chat_events(upstream, truncated), upstream)
