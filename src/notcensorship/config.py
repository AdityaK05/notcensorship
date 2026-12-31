import ipaddress
import os
from urllib.parse import urlsplit

# Loopback only: the API has no authentication.
HOST = "127.0.0.1"


def ollama_url() -> str:
    url = os.environ.get("NOTCENSORSHIP_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or "@" in parts.netloc:
        raise ValueError("NOTCENSORSHIP_OLLAMA_URL must be an http(s) URL without credentials")
    return url


def is_loopback(url: str) -> bool:
    host = urlsplit(url).hostname or ""
    try:
        return host == "localhost" or ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False
