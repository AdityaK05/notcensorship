"""Browser test of the built app against a real Ollama model."""

import os
from pathlib import Path

import httpx
import pytest

from notcensorship.api.main import create_app, static_dir
from notcensorship.config import ollama_url

sync_api = pytest.importorskip("playwright.sync_api", reason="pip install -e .[e2e]")
pytestmark = pytest.mark.real


@pytest.fixture
def model():
    try:
        found = httpx.get(f"{ollama_url()}/api/tags", timeout=5).json()["models"]
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        pytest.skip(f"Ollama unavailable: {exc}")
    local = [m for m in found if not m.get("remote_host") and not m.get("remote_model")]
    if not local:
        pytest.skip("No Ollama model installed")
    if not (static_dir() / "index.html").is_file():
        pytest.skip("App not built: npm --prefix frontend run build")
    return min(local, key=lambda m: m.get("size") or 0)["name"]


@pytest.fixture
def page():
    with sync_api.sync_playwright() as playwright:
        channel = os.environ.get("NOTCENSORSHIP_E2E_CHANNEL", "msedge" if os.name == "nt" else "")
        try:
            browser = playwright.chromium.launch(channel=channel or None)
        except sync_api.Error as exc:
            pytest.skip(f"No browser: {exc.message.splitlines()[0]}")
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        yield context.new_page()
        context.close()
        browser.close()


def test_chat_and_settings(serve, model, page):
    expect = sync_api.expect
    expect.set_options(timeout=180_000)
    problems: list[str] = []
    page.on("console", lambda m: m.type == "error" and problems.append(m.text))
    page.on("pageerror", lambda e: problems.append(str(e)))
    shots = os.environ.get("NOTCENSORSHIP_E2E_SHOTS")

    def shot(name):
        if shots:
            page.screenshot(path=Path(shots) / f"{name}.png")

    def go(name):
        page.get_by_role("navigation").get_by_role("link", name=name).click()

    def fits():
        return page.evaluate(
            "[document.body, ...document.querySelectorAll('.thread, .page')]"
            ".every(e => e.scrollWidth <= e.clientWidth)"
        )

    with serve(create_app()) as url:
        page.goto(f"{url}/#/settings")
        go("Settings")
        page.get_by_label("Model type").select_option("installed")
        page.get_by_label("Model name").select_option(model)
        use = page.get_by_role("button", name="Use this model")
        if use.count():
            use.click()
        expect(page.get_by_role("button", name="In use")).to_be_visible()
        page.get_by_label("Model type").select_option("other")
        page.get_by_label("Model name").fill("evil.example.com/model")
        expect(page.get_by_role("button", name="Download and use")).to_be_disabled()

        go("Chat")
        shot("home")
        message = page.get_by_role("textbox", name="Message")
        message.fill("Say hello. Repeat this text exactly: <b>bold</b>")
        message.press("Enter")
        expect(page.get_by_role("button", name="Try again")).to_be_visible()
        # Model and user text are never turned into markup.
        assert page.locator(".thread b").count() == 0
        shot("reply")

        message.fill("Count from 1 to 500, one number per line.")
        message.press("Enter")
        expect(page.locator(".turn.model.live .answer")).not_to_be_empty()
        page.get_by_role("button", name="Stop").click()
        expect(page.get_by_text("Stopped", exact=True)).to_be_visible()

        page.reload()
        expect(page.locator(".turn")).to_have_count(4)

        page.set_viewport_size({"width": 320, "height": 640})
        page.emulate_media(color_scheme="dark")
        assert fits()
        shot("mobile-chat")
        go("Settings")
        assert fits()
        shot("mobile-settings")

        go("Chat")
        page.once("dialog", lambda dialog: dialog.accept())
        page.get_by_role("button", name="New chat").click()
        expect(page.locator(".turn")).to_have_count(0)
    assert problems == []
