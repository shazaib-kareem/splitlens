"""Optional end-to-end check. Run after installing Playwright and Chromium."""
import json
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

from splitlens.audit import scan
from splitlens.report import write_reports


def main():
    source = Path(__file__).resolve().parents[1] / "examples/landscapes"
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as engine:
        write_reports(source, temp, scan(source), True)
        browser = engine.chromium.launch()
        page = browser.new_page(viewport={"width": 1340, "height": 900})
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.goto((Path(temp) / "index.html").as_uri())
        assert page.locator(".entry").count() == 7
        assert page.locator("img").first.evaluate("img => img.naturalWidth > 0")
        for i in range(7):
            page.locator(".entry").nth(i).click()
        page.select_option("#filter", "similar")
        assert "distance" in page.locator("#detail").inner_text()
        page.fill("#search", "none")
        assert page.locator("#export").is_disabled()
        page.fill("#search", "dunes")
        with page.expect_download() as download:
            page.click("#export")
        assert len(json.loads(download.value.path().read_text(encoding="utf-8"))) == 1
        page.select_option("#filter", "")
        page.fill("#search", "")
        for width in [390, 320, 810, 1024]:
            page.set_viewport_size({"width": width, "height": 840})
            assert page.evaluate("document.documentElement.scrollWidth") <= width
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    main()
