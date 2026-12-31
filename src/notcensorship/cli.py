import os
import socket
import threading
import time
import webbrowser
from typing import Annotated

import typer

from . import __version__

app = typer.Typer(add_completion=False)
# Loopback only: the API has no authentication.
HOST = "127.0.0.1"


def _show_version(value: bool) -> None:
    if value:
        typer.echo(f"notcensorship {__version__}")
        raise typer.Exit()


def _open_when_ready(server, url: str) -> None:
    while not server.started:
        time.sleep(0.1)
    webbrowser.open(url)


@app.command()
def serve(
    port: Annotated[int, typer.Option(min=1, max=65535)] = 8765,
    no_browser: Annotated[
        bool, typer.Option("--no-browser", help="Do not open a browser.")
    ] = False,
    version: Annotated[
        bool, typer.Option("--version", callback=_show_version, is_eager=True, help="Show version.")
    ] = False,
):
    """Chat with local models in your browser."""
    import uvicorn

    from .api.main import create_app, static_dir

    listener = socket.socket()
    if os.name != "nt":  # On Windows this option would allow sharing a port in use.
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        listener.bind((HOST, port))
    except OSError:
        listener.close()
        typer.echo(f"Error: port {port} is in use. Try --port {port % 65535 + 1}.", err=True)
        raise typer.Exit(1) from None
    if not (static_dir() / "index.html").is_file():
        typer.echo(
            "Web app not built (npm --prefix frontend run build). Serving the API only.", err=True
        )
    url = f"http://{HOST}:{port}"
    typer.echo(f"!Censorship on {url} (Ctrl+C to stop)")
    server = uvicorn.Server(uvicorn.Config(create_app(), host=HOST, port=port, access_log=False))
    if not no_browser:
        threading.Thread(target=_open_when_ready, args=(server, url), daemon=True).start()
    server.run(sockets=[listener])
