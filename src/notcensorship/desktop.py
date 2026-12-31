"""Windows desktop app: the local server and a native WebView2 window in one process."""

import ctypes
import logging
import os
import socket
import subprocess
import sys
import threading
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from . import __version__
from .config import DEFAULT_OLLAMA_URL, HOST, ollama_url

APP_NAME = "!Censorship"
# The window stores the chat per address, so the port must be the same on every launch.
PORT = 47615
# The installer and uninstaller wait on this name (AppMutex in installer.iss).
MUTEX = "NotCensorship.Desktop"
EDITING = {"undo", "redo", "cut", "copy", "paste", "pasteAndMatchStyle", "selectAll"}


def data_dir() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "NotCensorship"


def show_error(message: str) -> None:
    ctypes.windll.user32.MessageBoxW(None, message, APP_NAME, 0x10)  # MB_ICONERROR


def claim_instance() -> int | None:
    """Return a handle to hold while running, or None if the app is already open."""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = kernel32.CreateMutexW(None, False, MUTEX)
    return None if ctypes.get_last_error() == 183 else handle  # ERROR_ALREADY_EXISTS


def find_window() -> int | None:
    user32 = ctypes.windll.user32
    kind = ctypes.create_unicode_buffer(256)
    window = 0
    while window := user32.FindWindowExW(None, window, None, APP_NAME):
        user32.GetClassNameW(window, kind, len(kind))
        # Browsers register hidden windows titled like their tabs; ours is a WinForms window.
        if kind.value.startswith("WindowsForms"):
            return window
    return None


def focus_running() -> None:
    user32 = ctypes.windll.user32
    if window := find_window():
        if user32.IsIconic(window):
            user32.ShowWindow(window, 9)  # SW_RESTORE
        user32.SetForegroundWindow(window)


def ollama_listening() -> bool:
    with socket.socket() as probe:
        probe.settimeout(0.5)
        return probe.connect_ex((HOST, 11434)) == 0


def start_ollama() -> None:
    """Start an installed Ollama that is not running, the way its own shortcut does."""
    if ollama_url() != DEFAULT_OLLAMA_URL or ollama_listening():
        return
    program = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama app.exe"
    if program.is_file():
        try:
            # Through Explorer, like a double-click: started as our child it may never serve.
            subprocess.Popen(["explorer.exe", str(program)])
        except OSError:
            logging.exception("Could not start Ollama")


def allow_editing_menu(window) -> None:
    """Give right-click Cut, Copy and Paste, without the browser entries such as Reload."""

    def trim(_, args):
        items = args.MenuItems
        for index in reversed(range(items.Count)):
            if items[index].Name not in EDITING:
                items.RemoveAt(index)
        args.Handled = items.Count == 0

    def ready(control, args):
        if args.IsSuccess:
            control.CoreWebView2.Settings.AreDefaultContextMenusEnabled = True
            control.CoreWebView2.ContextMenuRequested += trim

    # pywebview turns the menu off in its own handler, which was subscribed first.
    window.native.browser.webview.CoreWebView2InitializationCompleted += ready


def run() -> int:
    import webview
    from webview.platforms import winforms

    from .server import build_server, listen

    # Without WebView2 pywebview falls back to Internet Explorer, which cannot run the app.
    if winforms.renderer != "edgechromium":
        show_error(
            "The Microsoft Edge WebView2 Runtime is missing.\n\n"
            "Install it from https://developer.microsoft.com/microsoft-edge/webview2"
        )
        return 1
    try:
        listener = listen(PORT)
    except OSError:
        show_error(f"Another program is using port {PORT}. Close it and start {APP_NAME} again.")
        return 1
    start_ollama()
    # Lets Export save a file through the usual Windows dialog.
    webview.settings["ALLOW_DOWNLOADS"] = True
    # A windowed program has no console, so uvicorn must not set up console logging.
    server = build_server(PORT, log_config=None, timeout_graceful_shutdown=3)
    thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
    thread.start()
    while not server.started:
        if not thread.is_alive():
            raise RuntimeError("The local server did not start")
        time.sleep(0.05)

    window = webview.create_window(
        APP_NAME,
        # Each version has its own address, so a page cached by an earlier one is not reused.
        f"http://{HOST}:{PORT}/?v={__version__}",
        width=1100,
        height=780,
        min_size=(380, 500),
        text_select=True,
        zoomable=True,
    )
    window.events.before_show += allow_editing_menu
    try:
        webview.start(
            gui="edgechromium", private_mode=False, storage_path=str(data_dir() / "webview")
        )
    finally:
        server.should_exit = True
        thread.join(5)
    return 0


def main() -> None:
    instance = claim_instance()
    if instance is None:
        focus_running()
        return
    log = data_dir() / "logs" / "app.log"
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            handlers=[RotatingFileHandler(log, maxBytes=1_000_000, backupCount=2)],
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        )
        code = run()
    except Exception:
        logging.exception("The desktop app failed")
        show_error(f"{APP_NAME} stopped because of an error.\n\nDetails: {log}")
        code = 1
    sys.exit(code)


if __name__ == "__main__":
    main()
