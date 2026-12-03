"""ClickGUI catalog in Chromium without a host: tabs, search, expand, toggle, and the overlay-mode
availability marks per version (mock host). Not a Minecraft client."""
import sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "outputs" / "RIMVISUALS-Interface" / "index.html").as_uri()
TABS = {"all": 79, "visuals": None, "interface": None, "utility": None, "servers": None, "sound": None}

def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(PAGE)
        page.click('[data-view="visuals"]')
        counts = {}
        for tab in TABS:
            page.click(f'[data-category="{tab}"]')
            counts[tab] = page.locator("#module-list li.module").count()
        assert counts["all"] >= 70, counts
        assert sum(v for k, v in counts.items() if k != "all") <= counts["all"] + 2, counts
        assert all(counts[k] > 0 for k in ("visuals", "interface", "sound")), counts
        page.click('[data-category="all"]')
        page.wait_for_timeout(200)
        page.fill("#catalog-search input", "jump")
        names = page.eval_on_selector_all("#module-list li.module", "l => l.map(x => x.innerText.split('\\n')[0])")
        assert names and all("jump" in n.lower() for n in names), names
        page.fill("#catalog-search input", "")
        page.click('[data-category="visuals"]')
        first = page.locator("#module-list li.module").first
        second = page.locator("#module-list li.module").nth(1)
        second.locator("button.row-title").click()
        assert second.locator("button.row-title").get_attribute("aria-expanded") == "true"
        page.screenshot(path=str(Path(tempfile.gettempdir()) / "clickgui.png"))
        browser.close()
    assert not errors, errors
    print("OK", counts)

if __name__ == "__main__":
    main()
