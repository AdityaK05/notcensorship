"""Bind the loopback port and build the HTTP server shared by the CLI and the desktop app."""

import os
import socket

import uvicorn

from .api.main import create_app
from .config import HOST


def listen(port: int) -> socket.socket:
    """Claim the port up front, so a port in use fails before anything else starts."""
    listener = socket.socket()
    if os.name != "nt":  # On Windows this option would allow sharing a port in use.
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        listener.bind((HOST, port))
    except OSError:
        listener.close()
        raise
    return listener


def build_server(port: int, **options) -> uvicorn.Server:
    config = uvicorn.Config(create_app(), host=HOST, port=port, access_log=False, **options)
    return uvicorn.Server(config)
