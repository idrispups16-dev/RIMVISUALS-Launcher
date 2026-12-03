"""Canvas previews of the new Kill Effect figures: draw at fixed ages, check they paint and finish, save a sheet."""
import sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

DIR = Path(__file__).resolve().parents[1] / "outputs" / "RIMVISUALS-Interface"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.gettempdir())
SHOTS = {"shahed": [0.05, .25, .5, .7, .78, .9, 1.2, 1.7], "ovulation": [.1, .3, .6, 1.0, 1.4, 1.9, 2.1, 2.5],
         "prison": [.1, .3, .5, .65, .8, 1.1, 1.6, 1.95, 2.1]}
PAGE = """<!doctype html><meta charset=utf-8><body style=margin:0;background:#101218>
<script src="%s"></script><script>
window.frames = {};
function shot(id, age) {
  const canvas = document.createElement('canvas'); canvas.style.cssText = 'width:300px;height:340px;position:absolute;left:0;top:0';
  document.body.append(canvas);
  let callback; const realRaf = window.requestAnimationFrame; window.requestAnimationFrame = cb => { callback = cb; return 1; };
  const nowStub = performance.now; let T = 1000; performance.now = () => T;
  const fx = createRIMVISUALSEffects(canvas);
  fx.configure({scenes: 24, pixels: 1});
  fx.play(id, {x: .5, y: .8, size: 1.4});
  const duration = fx.durationMs(id, 1);
  callback(1000 + age * 1000);
  const url = canvas.toDataURL();
  const ctx = canvas.getContext('2d');
  const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
  let painted = 0; for (let i = 3; i < pixels.length; i += 4) if (pixels[i] > 8) painted++;
  canvas.remove(); performance.now = nowStub; window.requestAnimationFrame = realRaf;
  return {url, painted, duration};
}
</script>""" % (DIR / "effects.js").as_uri()

def main():
    errors = []
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        page = p.chromium.launch().new_page(viewport={"width": 900, "height": 400})
        page.on("pageerror", lambda e: errors.append(str(e)))
        f = Path(tmp) / "p.html"; f.write_text(PAGE, encoding="utf-8"); page.goto(f.as_uri())
        for name, ages in SHOTS.items():
            results = [page.evaluate("([i,a]) => shot(i,a)", [name, age]) for age in ages]
            duration = results[0]["duration"] / 1000
            assert max(r["painted"] for r in results) > 800, (name, [r["painted"] for r in results])
            done = page.evaluate("([i,a]) => shot(i,a)", [name, duration + .02])
            assert done["painted"] == 0, (name, "must finish", duration, done["painted"])
            assert sum(r["painted"] > 100 for r in results) >= len(ages) - 2, (name, [r["painted"] for r in results])
            html = "".join(f'<img src="{r["url"]}" style="width:300px;height:340px;background:#14161c">' for r in results)
            page.set_content(f"<body style=margin:0;background:#101218;display:flex;flex-wrap:wrap>{html}")
            page.wait_for_timeout(100)
            page.screenshot(path=str(OUT / f"preview-{name}.png"), full_page=True)
            page.goto(f.as_uri())
    assert not errors, errors
    print("OK")

main()
