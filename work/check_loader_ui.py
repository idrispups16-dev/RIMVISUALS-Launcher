"""Loader UI in Chromium with a mocked Electron host: tabs, sessions, CONNECT, skin persistence.

Mock IPC only. This is not the Electron window and not a Minecraft client.
"""
import base64, struct, sys, tempfile, zlib
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "outputs" / "RIMVISUALS-Interface" / "index.html").as_uri()

def png(width, height):
    raw = b"".join(b"\x00" + bytes([200, 40, 120, 255]) * width for _ in range(height))
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")

MOCK = """
window.__calls = [];
window.__cb = {};
const sessions = [
  {id:'101', pid:1, version:'1.21.11', profile:'Singleplayer', singleplayer:true},
  {id:'102', pid:2, version:'1.8.9', profile:'', singleplayer:false},
  {id:'103', pid:3, version:'1.21.11', profile:'Singleplayer', singleplayer:true},
];
window.rimvisualsHost = {
  nativeLoader: true,
  listSessions: async () => sessions,
  connect: async (id) => { window.__calls.push(['connect', id]); return {...sessions.find(s => s.id === id), connected:true, overlayOnly:true}; },
  disconnect: async () => { window.__calls.push(['disconnect']); },
  focusGame: async (id) => { window.__calls.push(['focus', id]); return {ok:true}; },
  onAutoConnect: cb => window.__cb.auto = cb,
  onSessions: cb => window.__cb.sessions = cb,
  onDisconnect: cb => window.__cb.lost = cb,
  hurtCamera: async () => ({}), soundOptions: async () => ({}), nativeMenuKey: async () => ({}),
};
"""

def main():
    errors = []
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1100, "height": 720})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script(MOCK)
        page.goto(PAGE)
        page.wait_for_selector("#game-select option", state="attached")
        options = page.eval_on_selector_all("#game-select option", "o => o.map(x => x.textContent)")
        assert len(options) == 3, options
        assert any("1.8.9" in o for o in options), options
        assert sum("окно" in o for o in options) == 2, options  # two identical 1.21.11 windows are told apart
        for view in ("visuals", "skin", "home"):
            page.click(f'[data-view="{view}"]')
        page.select_option("#game-select", "102")
        page.click("#connect")
        page.wait_for_function("window.__calls.some(c => c[0]==='connect')")
        assert page.evaluate("window.__calls")[0] == ["connect", "102"]
        assert "1.8.9" in page.inner_text("#session")
        # connection lost reason reaches the user
        page.evaluate("window.__cb.lost('Minecraft перезапущен: окно создано новым процессом.')")
        assert "перезапущен" in page.inner_text("body")
        # skin: valid PNG persists, invalid is refused, reset clears
        page.click('[data-view="skin"]')
        good = Path(tmp) / "skin.png"; good.write_bytes(png(64, 64))
        page.set_input_files("#skin-file", str(good))
        page.wait_for_function("document.getElementById('skin-status').textContent.includes('сохранён')")
        assert page.evaluate("localStorage.getItem('rimvisuals-loader-skin')") is not None
        bad = Path(tmp) / "bad.png"; bad.write_bytes(png(10, 10))
        page.set_input_files("#skin-file", str(bad))
        page.wait_for_function("document.getElementById('skin-status').textContent.includes('64')")
        page.reload(); page.wait_for_selector("#game-select option", state="attached")
        page.click('[data-view="skin"]')
        assert page.is_enabled("#reset-skin"), "skin did not survive reload"
        page.click("#reset-skin")
        assert page.evaluate("localStorage.getItem('rimvisuals-loader-skin')") is None
        shot = Path(tempfile.gettempdir()) / "loader-ui.png"
        page.click('[data-view="home"]'); page.screenshot(path=str(shot))
        browser.close()
    assert not errors, errors
    print("OK", shot)

if __name__ == "__main__":
    main()
