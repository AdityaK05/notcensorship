"""Browser tests of the built app: all features against a fake Ollama, then a real model."""

import os
import struct
import zlib

import httpx
import pytest
from fake_ollama import fake_ollama

from notcensorship.api.main import create_app, static_dir
from notcensorship.providers.ollama import OllamaProvider
from notcensorship.providers.releases import Releases

sync_api = pytest.importorskip("playwright.sync_api", reason="pip install -e .[e2e]")


def png(width: int = 8, height: int = 8) -> bytes:
    """A plain red picture."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        check = struct.pack(">I", zlib.crc32(kind + data))
        return struct.pack(">I", len(data)) + kind + data + check

    rows = (b"\x00" + b"\xff\x00\x00" * width) * height
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    body = chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")
    return b"\x89PNG\r\n\x1a\n" + body


@pytest.fixture
def built():
    if not (static_dir() / "index.html").is_file():
        pytest.skip("App not built: npm --prefix frontend run build")


@pytest.fixture
def page():
    with sync_api.sync_playwright() as playwright:
        channel = os.environ.get("NOTCENSORSHIP_E2E_CHANNEL", "msedge" if os.name == "nt" else "")
        try:
            browser = playwright.chromium.launch(channel=channel or None)
        except sync_api.Error as exc:
            pytest.skip(f"No browser: {exc.message.splitlines()[0]}")
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        found = context.new_page()
        found.problems = []
        found.on("console", lambda m: m.type == "error" and found.problems.append(m.text))
        found.on("pageerror", lambda e: found.problems.append(str(e)))
        yield found
        context.close()
        browser.close()


class Ui:
    def __init__(self, page):
        self.page = page
        self.message = page.get_by_role("textbox", name="Message", exact=True)
        self.history = page.get_by_role("complementary", name="Chats")

    def go(self, name):
        self.page.get_by_role("navigation").get_by_role("link", name=name).click()

    def send(self, text):
        self.message.fill(text)
        self.message.press("Enter")

    def replied(self, turns):
        sync_api.expect(self.page.locator(".turn")).to_have_count(turns)
        sync_api.expect(self.page.get_by_role("button", name="Try again")).to_be_visible()

    def chat(self, title):
        return self.history.get_by_role("button", name=title, exact=True)

    def use_model(self, name):
        self.go("Settings")
        self.page.get_by_label("Model type").select_option("installed")
        self.page.get_by_label("Model name").select_option(name)
        use = self.page.get_by_role("button", name="Use this model")
        if use.count():
            use.click()
        sync_api.expect(self.page.get_by_role("button", name="In use")).to_be_visible()
        self.go("Chat")

    def attach(self, name, mime, data):
        self.page.get_by_label("Files to attach").set_input_files(
            {"name": name, "mimeType": mime, "buffer": data}
        )

    def fits(self):
        return self.page.evaluate(
            "[document.body, ...document.querySelectorAll('.thread, .page')]"
            ".every(e => e.scrollWidth <= e.clientWidth)"
        )


def test_every_feature(serve, built, page, tmp_path):
    expect = sync_api.expect
    expect.set_options(timeout=20_000)
    github = httpx.MockTransport(lambda _: httpx.Response(200, json={"tag_name": "v99.0.0"}))
    ui = Ui(page)

    with fake_ollama() as (ollama, state):
        state.models["custom:latest"] = {"size": 1, "digest": "d" * 64, "vision": False}
        app = create_app(OllamaProvider(ollama), releases=Releases(github))
        with serve(app) as url:
            page.goto(url)
            # A chat kept by an earlier version is carried over.
            page.evaluate(
                "localStorage.setItem('notcensorship.chat', JSON.stringify(["
                "{id: '1', role: 'user', content: 'An old question'},"
                "{id: '2', role: 'assistant', content: 'An old answer'}]))"
            )
            page.reload()
            expect(ui.chat("An old question")).to_be_visible()
            expect(page.get_by_text("An old answer")).to_be_visible()
            assert page.evaluate("localStorage.getItem('notcensorship.chat')") is None

            ui.use_model("tiny:1b")
            ui.go("Settings")
            builtin = page.get_by_role("checkbox", name="Use the model's built-in prompt")
            expect(builtin).not_to_be_checked()
            expect(page.get_by_text("Be careful.")).to_be_visible()
            page.get_by_label("Model type").select_option("other")
            page.get_by_label("Model name").fill("evil.example.com/model")
            expect(page.get_by_role("button", name="Download and use")).to_be_disabled()
            ui.go("Chat")

            # A new chat, with markup that must stay text.
            ui.history.get_by_role("button", name="New chat").click()
            expect(page.locator(".turn")).to_have_count(0)
            ui.send("Repeat: <b>bold</b>")
            ui.replied(2)
            assert page.locator(".thread b").count() == 0
            assert state.chats[-1]["messages"][0] == {"role": "system", "content": ""}

            ui.send("Count slowly")
            expect(page.locator(".turn.model.live .answer")).not_to_be_empty()
            page.get_by_role("button", name="Stop").click()
            expect(page.get_by_text("Stopped", exact=True)).to_be_visible()
            page.reload()
            expect(page.locator(".turn")).to_have_count(4)

            # A reply keeps going in its own chat while another one is open.
            ui.send("Count slowly again")
            expect(page.locator(".turn.model.live .answer")).not_to_be_empty()
            ui.chat("An old question").click()
            expect(page.locator(".turn")).to_have_count(2)
            ui.message.fill("Not while another chat is answering")
            expect(page.get_by_role("button", name="Send")).to_be_disabled()
            ui.message.fill("")
            ui.history.get_by_role("button", name="Repeat: <b>bold</b>").first.click()
            page.get_by_role("button", name="Stop").click()
            expect(page.locator(".turn")).to_have_count(6)

            with page.expect_download() as download:
                page.get_by_role("button", name="Export this chat").click()
            saved = tmp_path / "chat.md"
            download.value.save_as(saved)
            assert "## You\n\nRepeat: <b>bold</b>" in saved.read_text(encoding="utf-8")

            # Text files are read into the message.
            ui.history.get_by_role("button", name="New chat").click()
            ui.attach("notes.txt", "text/plain", b"The code is 42.")
            expect(page.get_by_role("list", name="Attachments")).to_contain_text("notes.txt")
            ui.send("What is the code?")
            ui.replied(2)
            sent = state.chats[-1]["messages"][-1]["content"]
            assert sent == "File notes.txt:\n```\nThe code is 42.\n```\n\nWhat is the code?"
            ui.attach("data.bin", "application/octet-stream", b"\x00\x01\x02")
            expect(page.get_by_role("alert")).to_contain_text("is not a text file")

            # Images need a model that can see.
            ui.attach("red.png", "image/png", png())
            expect(page.get_by_role("alert").filter(has_text="cannot see images")).to_be_visible()
            ui.message.fill("What colour?")
            expect(page.get_by_role("button", name="Send")).to_be_disabled()
            page.get_by_role("button", name="Remove image 1").click()
            expect(page.get_by_role("button", name="Send")).to_be_enabled()
            ui.message.fill("")
            ui.use_model("eyes:1b")
            ui.attach("red.png", "image/png", png())
            expect(page.get_by_role("img", name="Attached image 1")).to_be_visible()
            ui.send("What colour?")
            ui.replied(4)
            expect(page.locator(".turn.model").last).to_contain_text("I see 1 image(s).")
            assert state.chats[-1]["messages"][-1]["images"][0].startswith("/9j/")
            page.reload()
            expect(page.locator(".turn.you img")).to_have_count(1)

            # More than the model can read at once is reported, and the setting fixes it.
            ui.history.get_by_role("button", name="New chat").click()
            ui.attach("long.txt", "text/plain", b"word " * 6000)
            ui.send("Summarise this.")
            ui.replied(2)
            expect(page.get_by_text("Older messages were left out.")).to_be_visible()
            ui.go("Settings")
            page.get_by_label("Context length").select_option("16384")
            ui.go("Chat")
            ui.send("Thanks.")
            ui.replied(4)
            expect(page.locator(".turn.model").last).not_to_contain_text("left out")
            assert state.chats[-1]["options"]["num_ctx"] == 16384

            ui.go("Settings")
            installed = page.get_by_role("region", name="Installed models")
            installed.get_by_role("button", name="Update models now").click()
            expect(installed.get_by_role("status")).to_contain_text("Updated: tiny:1b.")
            expect(installed.get_by_role("status")).to_contain_text(
                "Could not check: custom:latest"
            )
            page.once("dialog", lambda dialog: dialog.accept())
            installed.get_by_role("button", name="Delete custom:latest").click()
            expect(installed.get_by_text("custom:latest", exact=True)).to_have_count(0)
            assert "custom:latest" not in state.models

            page.get_by_role("button", name="Check now").click()
            expect(page.get_by_text("Version 99.0.0 of !Censorship is available.")).to_be_visible()

            ui.go("Chat")
            expect(ui.history).to_be_visible()
            chats = ui.history.get_by_role("listitem")
            before = chats.count()
            page.once("dialog", lambda dialog: dialog.accept())
            ui.history.get_by_role("button", name="Delete chat: An old question").click()
            expect(chats).to_have_count(before - 1)
            page.reload()
            expect(chats).to_have_count(before - 1)

            # Deleting the chat that is being answered stops it for good.
            ui.history.get_by_role("button", name="New chat").click()
            ui.send("Count slowly then vanish")
            expect(page.locator(".turn.model.live .answer")).not_to_be_empty()
            page.once("dialog", lambda dialog: dialog.accept())
            doomed = "Delete chat: Count slowly then vanish"
            ui.history.get_by_role("button", name=doomed).click()
            expect(chats).to_have_count(before - 1)
            page.reload()
            expect(chats).to_have_count(before - 1)

            page.set_viewport_size({"width": 320, "height": 640})
            page.emulate_media(color_scheme="dark")
            assert ui.fits()
            expect(ui.history.get_by_role("list")).to_be_hidden()
            ui.history.get_by_role("button", name="Past chats").click()
            expect(ui.history.get_by_role("list")).to_be_visible()
            ui.go("Settings")
            assert ui.fits()
    assert page.problems == []


@pytest.mark.real
def test_chat_with_a_real_model(serve, built, model, page):
    expect = sync_api.expect
    expect.set_options(timeout=180_000)
    ui = Ui(page)
    with serve(create_app()) as url:
        page.goto(url)
        ui.use_model(model)
        ui.send("Say hello.")
        ui.replied(2)
        expect(page.locator(".turn.model .answer")).not_to_be_empty()
        ui.send("Count from 1 to 500, one number per line.")
        expect(page.locator(".turn.model.live .answer")).not_to_be_empty()
        page.get_by_role("button", name="Stop").click()
        expect(page.get_by_text("Stopped", exact=True)).to_be_visible()
    assert page.problems == []
