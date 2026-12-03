"""Config save/load (Zoom + one visual), theme and settings persistence across reload, in Chromium.
Local storage only, no game bridge. Not a Minecraft client."""
from pathlib import Path
from playwright.sync_api import sync_playwright

PAGE = (Path(__file__).resolve().parents[1] / "outputs" / "RIMVISUALS-Interface" / "index.html").as_uri()
MOCK = "window.rimvisualsHost = {nativeLoader:true, listSessions: async()=>[], onAutoConnect(){}, onSessions(){}, onDisconnect(){}, hurtCamera: async()=>({}), soundOptions: async()=>({}), nativeMenuKey: async()=>({})};"

def switch(page, module):
    return page.locator(f'#module-list li.module[data-id="{module}"] [role=switch]').first

def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(); page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script(MOCK)
        page.goto(PAGE); page.click('[data-view="visuals"]'); page.click('[data-category="all"]')
        page.fill("#catalog-search input", "zoom")
        zoom = switch(page, "zoom"); before = zoom.get_attribute("aria-checked")
        zoom.click(); assert zoom.get_attribute("aria-checked") != before
        zoom_on = zoom.get_attribute("aria-checked")
        page.fill("#catalog-search input", "jump")
        jump = switch(page, "jump"); jump_before = jump.get_attribute("aria-checked")
        jump.click(); jump_on = jump.get_attribute("aria-checked")
        assert jump_on != jump_before
        page.click('[data-category="profiles"]')
        page.fill(".profile-form input", "тест")
        page.click(".profile-form button[type=submit]")
        page.wait_for_selector('.profile-list [aria-label="Загрузить тест"]')
        # change both, then load the config: both come back
        page.click('[data-category="all"]')
        page.fill("#catalog-search input", "zoom"); switch(page, "zoom").click()
        page.fill("#catalog-search input", "jump"); switch(page, "jump").click()
        page.click('[data-category="profiles"]'); page.click('[aria-label="Загрузить тест"]')
        page.wait_for_function("document.querySelector('.profile-feedback').textContent.includes('Загружен')")
        page.click('[data-category="all"]')
        page.fill("#catalog-search input", "zoom"); assert switch(page, "zoom").get_attribute("aria-checked") == zoom_on
        page.fill("#catalog-search input", "jump"); assert switch(page, "jump").get_attribute("aria-checked") == jump_on
        # theme + settings + config survive a restart (reload keeps the same localStorage)
        page.click('[data-category="themes"]')
        tiles = page.locator(".theme-tile"); assert tiles.count() >= 2
        tiles.nth(1).click()
        name = tiles.nth(1).locator("strong").inner_text()
        page.reload(); page.click('[data-view="visuals"]'); page.click('[data-category="themes"]')
        assert page.locator('.theme-tile[aria-pressed="true"] strong').inner_text() == name
        page.click('[data-category="profiles"]'); assert page.locator('[aria-label="Загрузить тест"]').count() == 1
        page.click('[data-category="all"]'); page.fill("#catalog-search input", "zoom")
        assert switch(page, "zoom").get_attribute("aria-checked") == zoom_on
        browser.close()
    assert not errors, errors
    print("OK")

if __name__ == "__main__":
    main()
