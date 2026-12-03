"""Jarvis card, history and 50/day quota in Chromium with a stub context. Not a Minecraft client."""
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

DIR = Path(__file__).resolve().parents[1] / "outputs" / "RIMVISUALS-Interface"
HTML = f"""<!doctype html><meta charset=utf-8><div id=p></div>
<script src="{(DIR / 'game-settings.js').as_uri()}"></script>
<script src="{(DIR / 'jarvis.js').as_uri()}"></script>
<script>
window.log = [];
window.failNext = false;
window.state = {{jump:{{enabled:false}}}};
const modules = [{{id:'jump',name:'JumpCircles',category:'visuals',description:'Кольца',color:'#bce4d5'}}];
window.context = {{live:true, modules, findProfile:n=>null, settings:()=>window.state, canChange:()=>true,
  apply: p => {{ if (window.failNext) return Promise.reject(new Error('Minecraft не подтвердил: нет мира.'));
    for (const c of p.changes) window.state[c.id][c.field]=c.value; window.log.push(p.changes.map(c=>c.id+'.'+c.field+'='+c.value).join());
    return Promise.resolve('Minecraft подтвердил: ' + p.changes.length); }} }};
rimJarvis.render(document.getElementById('p'), context);
</script>"""

def ask(page, text):
    page.fill(".jarvis-form input", text)
    page.click(".jarvis-form button[type=submit]")

def main():
    errors = []
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "j.html"; f.write_text(HTML, encoding="utf-8")
        browser = p.chromium.launch(); page = browser.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f.as_uri())
        assert "осталось 50 из 50" in page.inner_text(".jarvis-note")
        ask(page, "включи JumpCircles")
        assert "осталось 49 из 50" in page.inner_text(".jarvis-note")
        assert page.is_visible(".jarvis-card") and "JumpCircles" in page.inner_text(".jarvis-card")
        ask(page, "выключи JumpCircles")  # card must be settled first
        assert "Прими или отклони" in page.inner_text(".jarvis-history")
        page.click("text=Отклонить")
        assert page.evaluate("log.length") == 0 and "отклонено" in page.inner_text(".jarvis-history")
        assert "осталось 49 из 50" in page.inner_text(".jarvis-note"), "decline must be free"
        ask(page, "включи JumpCircles"); page.click("text=Принять")
        page.wait_for_function("document.querySelector('.jarvis-history').innerText.includes('подтвердил')")
        assert page.evaluate("state.jump.enabled") is True
        assert "осталось 49 из 50" in page.inner_text(".jarvis-note"), "repeat of the same request is free"
        # error reason from the game is shown
        page.evaluate("failNext = true"); ask(page, "выключи JumpCircles"); page.click("text=Принять")
        page.wait_for_function("document.querySelector('.jarvis-history').innerText.includes('нет мира')")
        # quota survives reload and blocks at 50
        page.evaluate("localStorage.setItem('rimvisuals-jarvis-local-v1', JSON.stringify({day:new Date().toLocaleDateString('sv-SE'), requests:Array.from({length:50},(_, i)=>'q'+i)}))")
        page.reload()
        assert "осталось 0 из 50" in page.inner_text(".jarvis-note")
        ask(page, "включи JumpCircles")
        assert "лимит исчерпан" in page.inner_text(".jarvis-history")
        assert not page.is_visible(".jarvis-card")
        browser.close()
    assert not errors, errors
    print("OK")

if __name__ == "__main__":
    main()
