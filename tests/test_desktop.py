"""The Windows desktop window, driven through WebView2's debugging port.

Runs from source by default. Set NOTCENSORSHIP_INSTALLER to a built setup .exe to install it,
test the installed program and uninstall it again. An elevated terminal also tests an
all-users install. The model is a fake Ollama; set NOTCENSORSHIP_TEST_OLLAMA=real to use yours.
"""

import ctypes
import os
import re
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import httpx
import pytest
from conftest import smallest_local_model
from fake_ollama import fake_ollama
from test_e2e import Ui, png

from notcensorship.desktop import APP_NAME, PORT, find_window

if sys.platform != "win32":
    pytest.skip("Windows only", allow_module_level=True)
import winreg

sync_api = pytest.importorskip("playwright.sync_api", reason="pip install -e .[e2e]")

SILENT = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]
UNINSTALL_KEY = (
    r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
    r"\{75B6B616-DAAE-444E-87B4-3EDE092FADD6}_is1"
)
# WebView2 reads extra browser arguments from here, per program name.
POLICY_KEY = r"Software\Policies\Microsoft\Edge\WebView2\AdditionalBrowserArguments"
SETUP = os.environ.get("NOTCENSORSHIP_INSTALLER")
MODES = ["CURRENTUSER"]
if SETUP and ctypes.windll.shell32.IsUserAnAdmin():
    MODES.append("ALLUSERS")


def wait_for(condition, what: str, timeout: float = 90):
    deadline = time.monotonic() + timeout
    while not (result := condition()):
        if time.monotonic() > deadline:
            pytest.fail(f"Timed out waiting for {what}")
        time.sleep(0.2)
    return result


def port_free(port: int) -> bool:
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def installed_to() -> Path | None:
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive, UNINSTALL_KEY) as key:
                return Path(winreg.QueryValueEx(key, "InstallLocation")[0])
        except FileNotFoundError:
            pass
    return None


@pytest.fixture(scope="module", params=MODES)
def command(request):
    if not port_free(PORT):
        pytest.skip(f"Port {PORT} is in use; close {APP_NAME} first")
    if not SETUP:
        pytest.importorskip("webview", reason="pip install -e .[desktop]")
        yield [sys.executable, "-m", "notcensorship.desktop"]
        return
    if installed_to():
        pytest.skip(f"{APP_NAME} is already installed here; not replacing it")
    profile = "PROGRAMDATA" if request.param == "ALLUSERS" else "APPDATA"
    shortcut = Path(os.environ[profile]) / f"Microsoft/Windows/Start Menu/Programs/{APP_NAME}.lnk"
    subprocess.run([SETUP, *SILENT, f"/{request.param}"], check=True, timeout=900)
    target = installed_to()
    try:
        assert target and shortcut.is_file()
        assert ("Program Files" in str(target)) == (request.param == "ALLUSERS")
        yield [str(target / "NotCensorship.exe")]
    finally:
        subprocess.run([str(target / "unins000.exe"), *SILENT], check=True, timeout=600)
        # The uninstaller hands over to a temporary copy of itself and returns early.
        wait_for(
            lambda: not (target.exists() or shortcut.exists() or installed_to()),
            "the uninstall to remove everything",
        )


@contextmanager
def debugging(program: str):
    """Open a WebView2 debugging port only while the test runs; yield it and the extra env."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    argument = f"--remote-debugging-port={port}"
    if not ctypes.windll.shell32.IsUserAnAdmin():
        yield port, {"WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS": argument}
        return
    # An elevated WebView2 ignores user overrides, so this needs the machine policy.
    with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, POLICY_KEY) as key:
        winreg.SetValueEx(key, program, 0, winreg.REG_SZ, argument)
        try:
            yield port, {}
        finally:
            winreg.DeleteValue(key, program)


@contextmanager
def window_of(command: list[str], env: dict, debug_port: int):
    """Start the app, yield its page, then close the window and expect a clean exit."""
    process = subprocess.Popen(command, env=env)

    def page_loaded():
        assert process.poll() is None, "the app exited early"
        try:
            found = httpx.get(f"http://127.0.0.1:{debug_port}/json", timeout=2, trust_env=False)
        except httpx.HTTPError:
            return False
        return any(p.get("url", "").startswith(f"http://127.0.0.1:{PORT}") for p in found.json())

    try:
        wait_for(page_loaded, "the window to load")
        with sync_api.sync_playwright() as playwright:
            # Without no_defaults Playwright takes over downloads, hiding the app's Save dialog.
            browser = playwright.chromium.connect_over_cdp(
                f"http://127.0.0.1:{debug_port}", no_defaults=True
            )
            yield browser.contexts[0].pages[0]
        handle = wait_for(find_window, "the window handle")
        ctypes.windll.user32.PostMessageW(handle, 0x10, 0, 0)  # WM_CLOSE
        assert process.wait(30) == 0
        wait_for(lambda: port_free(PORT), "the server to stop")
    finally:
        if process.poll() is None:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], check=False)


def save_dialog() -> int | None:
    """The native file dialog the app window is showing, if any."""
    user32 = ctypes.windll.user32
    owner, dialog = find_window(), 0
    while dialog := user32.FindWindowExW(None, dialog, "#32770", None):
        if user32.GetWindow(dialog, 4) == owner:  # GW_OWNER
            return dialog
    return None


def test_desktop_app(command, tmp_path):
    with debugging(Path(command[0]).name) as (debug_port, extra):
        # A private data folder, so the real chat history is never touched.
        env = {**os.environ, "LOCALAPPDATA": str(tmp_path), **extra}
        if os.environ.get("NOTCENSORSHIP_TEST_OLLAMA") == "real":
            if not (model := smallest_local_model()):
                pytest.skip("Needs a running Ollama with a local model")
            use_the_app(command, env, debug_port, model, vision=False)
        else:
            with fake_ollama() as (url, _):
                env["NOTCENSORSHIP_OLLAMA_URL"] = url
                use_the_app(command, env, debug_port, "eyes:1b", vision=True)
    log = tmp_path / "NotCensorship" / "logs" / "app.log"
    assert log.read_text(encoding="utf-8") == ""


def use_the_app(command: list[str], env: dict, debug_port: int, model: str, vision: bool):
    expect = sync_api.expect
    expect.set_options(timeout=180_000)
    problems: list[str] = []

    with window_of(command, env, debug_port) as page:
        page.on("console", lambda m: m.type == "error" and problems.append(m.text))
        page.on("pageerror", lambda e: problems.append(str(e)))
        expect(page).to_have_title(APP_NAME)
        ui = Ui(page)
        ui.go("Settings")
        prompt = page.get_by_role("checkbox", name="Use the model's built-in prompt")
        expect(prompt).not_to_be_checked()
        page.get_by_label("Instructions (optional)").fill("Reply briefly.")

        # A second launch only brings the open window forward.
        assert subprocess.run(command, env=env, timeout=60, check=False).returncode == 0

        ui.use_model(model)
        ui.go("Settings")
        expect(
            page.get_by_text(re.compile("Built-in prompt of|has no built-in prompt"))
        ).to_be_visible()
        ui.go("Chat")
        if vision:
            ui.attach("red.png", "image/png", png())
            expect(page.get_by_role("img", name="Attached image 1")).to_be_visible()
        ui.send("Say hello.")
        ui.replied(2)
        expect(page.locator(".turn.model .answer")).not_to_be_empty()
        page.get_by_role("button", name="Copy", exact=True).click()
        expect(page.get_by_role("button", name="Copied")).to_be_visible()

        # Export opens the usual Windows Save dialog.
        page.get_by_role("button", name="Export this chat").click()
        dialog = wait_for(save_dialog, "the Save dialog", 30)
        ctypes.windll.user32.PostMessageW(dialog, 0x10, 0, 0)
        wait_for(lambda: not save_dialog(), "the Save dialog to close", 30)

    with window_of(command, env, debug_port) as page:
        page.on("pageerror", lambda e: problems.append(str(e)))
        ui = Ui(page)
        expect(page.locator(".turn")).to_have_count(2)
        if vision:
            expect(page.locator(".turn.you img")).to_have_count(1)
        ui.go("Settings")
        expect(page.get_by_label("Instructions (optional)")).to_have_value("Reply briefly.")
        ui.go("Chat")
        ui.history.get_by_role("button", name="New chat").click()
        expect(page.locator(".turn")).to_have_count(0)
        page.once("dialog", lambda dialog: dialog.accept())
        ui.history.get_by_role("button", name="Delete chat: Say hello.").click()
        expect(ui.history.get_by_role("listitem")).to_have_count(0)
    assert problems == []
