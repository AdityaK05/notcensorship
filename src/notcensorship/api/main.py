import mimetypes
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from .. import __version__
from ..providers.errors import ContextTooSmall, ModelMissing, ProviderError
from ..providers.ollama import OllamaProvider
from ..providers.releases import Releases
from . import chat, models, system
from .security import HEADERS, RateLimit, SecurityMiddleware, TooMany, error_response


def static_dir() -> Path:
    return Path(__file__).resolve().parents[1] / "static"


def create_app(
    provider: OllamaProvider | None = None,
    static: Path | None = None,
    releases: Releases | None = None,
) -> FastAPI:
    provider = provider or OllamaProvider()
    static = static or static_dir()
    releases = releases or Releases()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        await provider.close()
        await releases.close()

    app = FastAPI(
        title="!Censorship",
        version=__version__,
        docs_url=None,
        redoc_url=None,
        lifespan=lifespan,
    )
    app.state.provider = provider
    app.state.releases = releases
    app.state.chat_limit = RateLimit()
    app.state.pull_limit = RateLimit()
    app.add_middleware(SecurityMiddleware)

    @app.exception_handler(TooMany)
    def too_many(_, exc: TooMany):
        response = error_response(429, "rate_limited", f"Too many requests. Retry in {exc.wait} s.")
        response.headers["Retry-After"] = str(exc.wait)
        return response

    @app.exception_handler(ProviderError)
    def provider_error(_, exc: ProviderError):
        status = 400 if isinstance(exc, ModelMissing | ContextTooSmall) else 503
        return error_response(status, exc.code, str(exc))

    @app.exception_handler(RequestValidationError)
    def invalid_request(_, exc: RequestValidationError):
        errors = exc.errors()
        if any(e["type"] == "json_invalid" for e in errors):
            return error_response(400, "bad_json", "Request body is not valid JSON")
        # The submitted values are left out so they are not echoed back.
        details = [{"field": ".".join(map(str, e["loc"][1:])), "message": e["msg"]} for e in errors]
        return error_response(422, "validation_error", "Request validation failed", details)

    @app.exception_handler(HTTPException)
    def http_error(_, exc: HTTPException):
        code = "not_found" if exc.status_code == 404 else "http_error"
        return error_response(exc.status_code, code, str(exc.detail))

    @app.exception_handler(Exception)
    def unexpected(_, exc: Exception):
        message = "Unexpected error; details are in the server log"
        response = error_response(500, "internal_error", message)
        # This handler runs outside the security middleware, so set its headers here.
        response.headers.update({**HEADERS, "Cache-Control": "no-store"})
        return response

    for router in (system.router, chat.router, models.router):
        app.include_router(router)

    if (static / "index.html").is_file():
        # The Windows registry can map .js to text/plain, which nosniff would block.
        mimetypes.add_type("text/javascript", ".js")
        mimetypes.add_type("text/css", ".css")
        app.mount("/", StaticFiles(directory=static, html=True))
    return app
