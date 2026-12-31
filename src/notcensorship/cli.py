import threading
import time
import webbrowser
from typing import Annotated

import typer

from . import __version__
from .config import HOST

app = typer.Typer(add_completion=False)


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
    from .api.main import static_dir
    from .server import build_server, listen

    try:
        listener = listen(port)
    except OSError:
        typer.echo(f"Error: port {port} is in use. Try --port {port % 65535 + 1}.", err=True)
        raise typer.Exit(1) from None
    if not (static_dir() / "index.html").is_file():
        typer.echo(
            "Web app not built (npm --prefix frontend run build). Serving the API only.", err=True
        )
    url = f"http://{HOST}:{port}"
    typer.echo(f"!Censorship on {url} (Ctrl+C to stop)")
    server = build_server(port)
    if not no_browser:
        threading.Thread(
            target=_open_when_ready, args=(server, f"{url}/?v={__version__}"), daemon=True
        ).start()
    server.run(sockets=[listener])
