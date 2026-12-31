import json
import re
from collections.abc import AsyncIterator

import httpx

from ..config import is_loopback, ollama_url
from .errors import (
    ContextTooSmall,
    MalformedReply,
    ModelMissing,
    ProviderError,
    ProviderTimeout,
    Unreachable,
)

# Loading a large model on a slow machine can take minutes before the first byte.
STREAM_TIMEOUT = httpx.Timeout(600, connect=5)
MISSING = "That model is not installed. Download it in Settings."
TOO_LONG = "This is more than the model can read at once. Raise Context length in Settings."
CONTEXT_ERROR = re.compile(r"exceed\w*\b.*\bcontext|context.*\bexceed", re.IGNORECASE)


def is_remote(model: dict) -> bool:
    """Ollama lists cloud and proxied models beside local ones; their prompts leave the machine."""
    return bool(model.get("remote_host") or model.get("remote_model"))


class OllamaProvider:
    def __init__(self, url: str | None = None, transport: httpx.AsyncBaseTransport | None = None):
        self.url = url or ollama_url()
        # Environment proxies must never see loopback traffic.
        self._client = httpx.AsyncClient(
            base_url=self.url, transport=transport, trust_env=not is_loopback(self.url)
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def _send(self, method: str, path: str, **kwargs) -> httpx.Response:
        request = self._client.build_request(method, path, **kwargs)
        try:
            return await self._client.send(request, stream=True)
        except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
            raise Unreachable(f"Cannot reach Ollama at {self.url}. Is it running?") from exc
        except httpx.TimeoutException as exc:
            raise ProviderTimeout("Ollama did not reply in time") from exc
        except httpx.HTTPError as exc:
            raise Unreachable(f"Connection to Ollama failed: {type(exc).__name__}") from exc

    async def _json(self, method: str, path: str, **kwargs) -> dict:
        response = await self._send(method, path, timeout=10, **kwargs)
        try:
            await response.aread()
            if response.status_code == 404 and path == "/api/show":
                raise ModelMissing(MISSING)
            if response.status_code != 200:
                raise ProviderError(f"Ollama returned HTTP {response.status_code}")
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise MalformedReply("Ollama reply could not be read") from exc
        finally:
            await response.aclose()
        if not isinstance(data, dict):
            raise MalformedReply("Ollama reply was not a JSON object")
        return data

    async def version(self) -> str:
        return str((await self._json("GET", "/api/version")).get("version", "unknown"))

    async def show(self, model: str) -> dict:
        return await self._json("POST", "/api/show", json={"model": model})

    async def delete(self, model: str) -> None:
        response = await self._send("DELETE", "/api/delete", json={"model": model}, timeout=60)
        await response.aclose()
        if response.status_code == 404:
            raise ModelMissing("That model is not installed")
        if response.status_code != 200:
            raise ProviderError(f"Ollama returned HTTP {response.status_code}")

    async def models(self) -> list[dict]:
        found = (await self._json("GET", "/api/tags")).get("models")
        if not isinstance(found, list) or not all(
            isinstance(m, dict) and isinstance(m.get("name"), str) for m in found
        ):
            raise MalformedReply("Ollama model list has an unexpected shape")
        return found

    async def open_stream(self, path: str, payload: dict) -> httpx.Response:
        """Start a streaming request. The caller closes the response, which stops Ollama."""
        response = await self._send("POST", path, json=payload, timeout=STREAM_TIMEOUT)
        if response.status_code == 200:
            return response
        try:
            await response.aread()
            detail = str(response.json()["error"])[:300]
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            detail = f"HTTP {response.status_code}"
        finally:
            await response.aclose()
        if response.status_code == 404 and path == "/api/chat":
            raise ModelMissing(MISSING)
        if path == "/api/chat" and CONTEXT_ERROR.search(detail):
            raise ContextTooSmall(TOO_LONG)
        raise ProviderError(f"Ollama: {detail}")


async def read_stream(response: httpx.Response) -> AsyncIterator[dict]:
    """Yield the JSON objects of an Ollama stream."""
    try:
        async for line in response.aiter_lines():
            if not line.strip():
                continue
            try:
                data = json.loads(line)
            except ValueError as exc:
                raise MalformedReply("Ollama sent a line that is not JSON") from exc
            if not isinstance(data, dict):
                raise MalformedReply("Ollama sent an unexpected line")
            if error := data.get("error"):
                raise ProviderError(f"Ollama: {str(error)[:300]}")
            yield data
    except httpx.TimeoutException as exc:
        raise ProviderTimeout("Ollama stopped responding") from exc
    except httpx.HTTPError as exc:
        raise Unreachable("The connection to Ollama was lost") from exc
