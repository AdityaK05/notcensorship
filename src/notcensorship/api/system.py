"""The state of the app and of Ollama, and whether a newer version of the app exists."""

from fastapi import APIRouter, Request

from .. import __version__
from ..config import RELEASES_PAGE, is_loopback
from ..providers.errors import ProviderError

router = APIRouter()


def as_numbers(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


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


@router.get("/api/update")
async def update(request: Request) -> dict:
    latest = await request.app.state.releases.latest()
    return {
        "current": __version__,
        "latest": latest,
        "newer": as_numbers(latest) > as_numbers(__version__),
        "url": RELEASES_PAGE,
    }
