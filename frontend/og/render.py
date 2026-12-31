"""Render the 1200x630 social preview from the dashboard's brand colors.

Run from the repository root:  python frontend/og/render.py
"""

import os
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
TARGET = HERE.parent / "public" / "og-image.png"

with sync_playwright() as playwright:
    channel = os.environ.get("NOTCENSORSHIP_E2E_CHANNEL", "msedge" if os.name == "nt" else "")
    browser = playwright.chromium.launch(channel=channel or None)
    page = browser.new_page(viewport={"width": 1200, "height": 630})
    page.goto((HERE / "card.html").as_uri())
    page.screenshot(path=TARGET)
    browser.close()
print(f"Wrote {TARGET}")
