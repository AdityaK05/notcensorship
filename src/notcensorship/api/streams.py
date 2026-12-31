"""Streaming responses shared by the chat, download and update endpoints."""

import json
from collections.abc import AsyncGenerator

from fastapi.responses import StreamingResponse


def event(kind: str, **fields) -> str:
    return json.dumps({"type": kind, **fields}) + "\n"


def number(value: object) -> int | None:
    return value if isinstance(value, int) else None


class NdjsonResponse(StreamingResponse):
    """Closes the Ollama stream however the response ends, so Stop really stops the model."""

    def __init__(self, events: AsyncGenerator[str], upstream=None):
        super().__init__(events, media_type="application/x-ndjson")
        self.events = events
        self.upstream = upstream

    async def __call__(self, scope, receive, send):
        try:
            await super().__call__(scope, receive, send)
        finally:
            await self.events.aclose()
            if self.upstream is not None:
                await self.upstream.aclose()
