"""Ask GitHub for the latest released version; only when the user wants to know."""

import re
import ssl

import httpx

from ..config import LATEST_RELEASE_API
from .errors import UpdateCheckFailed


class Releases:
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None):
        # The Windows certificate store, so a company proxy that inspects TLS still works.
        self._client = httpx.AsyncClient(
            transport=transport,
            verify=ssl.create_default_context(),
            timeout=10,
            follow_redirects=True,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "NotCensorship"},
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def latest(self) -> str:
        try:
            response = await self._client.get(LATEST_RELEASE_API)
            response.raise_for_status()
            found = re.fullmatch(r"v?(\d+\.\d+\.\d+)", str(response.json()["tag_name"]))
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise UpdateCheckFailed("Could not ask GitHub for the latest version") from exc
        if not found:
            raise UpdateCheckFailed("The latest release has an unexpected version number")
        return found[1]
