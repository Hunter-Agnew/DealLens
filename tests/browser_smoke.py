"""Run after npm run build with Playwright and Chromium installed."""

from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    url = (Path(__file__).resolve().parents[1] / "web" / "DealLens.html").as_uri()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in (390, 1440):
            page = browser.new_page(viewport={"width": width, "height": 960})
            page.goto(url)
            page.locator(".row").first.wait_for()
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            page.get_by_label("Sort deals").select_option("margin")
            assert "Cirrus" in page.locator(".row").first.inner_text()
            page.get_by_text("Sensitivity", exact=True).click()
            assert page.locator("tbody tr").count() == 5
            page.get_by_label("Save company").click()
            page.get_by_text("Saved (1)").click()
            assert page.locator(".row").count() == 1
            with page.expect_download() as memo:
                page.get_by_text("Memo", exact=True).click()
            assert "5,000" in memo.value.path().read_text()
            for label in [
                "Import deals",
                "Extract statement",
                "Load sample statement",
                "Extract locally",
                "Add to pipeline",
            ]:
                page.get_by_text(label, exact=True).click()
            page.locator("h2", has_text="Aspen Devices").wait_for()
            page.reload()
            for label in [
                "Import deals",
                "Load example",
                "Review rows",
                "Add to pipeline",
            ]:
                page.get_by_text(label, exact=True).click()
            page.locator("h2", has_text="Aspen Devices").wait_for()
            page.close()
        browser.close()


if __name__ == "__main__":
    main()
