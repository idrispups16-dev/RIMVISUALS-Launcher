const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

class TestElement {
  children = [];
  dataset = {};
  style = {setProperty: (name, value) => { this.style[name] = value; }};
  classes = new Set();
  classList = {
    toggle: (name, enabled) => enabled ? this.classes.add(name) : this.classes.delete(name),
  };

  append(...elements) { this.children.push(...elements); }
  replaceChildren(...elements) { this.children = elements; }
  setAttribute(name, value) { this[name] = value; }
}

function find(element, id) {
  if (element.dataset.playerHud === id) return element;
  for (const child of element.children) {
    const result = find(child, id);
    if (result) return result;
  }
  return null;
}

function content(element) {
  return [element.textContent, ...element.children.map(content)].filter(Boolean).join(" ");
}

const scripts = path.resolve(__dirname, "../outputs/RIMVISUALS-Interface");
const window = {};
const root = new TestElement();
let now = 0;
let interval;
vm.runInNewContext(fs.readFileSync(path.join(scripts, "player-hud.js"), "utf8"), {
  window,
  performance: {now: () => now},
  document: {createElement: () => new TestElement()},
  setInterval(callback) { interval = callback; return 1; },
  clearInterval() { interval = undefined; },
});

const hud = window.createRIMVISUALSPlayerHud(root);
const ids = ["cps-hud", "keystrokes-hud", "session-hud", "hotkeys-hud", "performance-hud", "aspect-ratio"];
const settings = Object.fromEntries(ids.map(id => [id, {enabled: true}]));
settings["aspect-ratio"].variant = "4:3";
hud.render(settings, {active: true, demo: false});
const panel = id => find(root, id);
for (const id of ids) assert.equal(panel(id).hidden, false, id);
assert.equal(panel("aspect-ratio").style["--rim-player-ratio"], 4 / 3);
assert.match(content(panel("hotkeys-hud")), /ClickGUI Right Shift.*G/);
hud.bindings([{label: "Example", key: "H"}]);
assert.match(content(panel("hotkeys-hud")), /Example H/);

hud.session("game");
hud.input({down: []});
hud.input({down: ["KeyW", "Space", "ShiftRight", "MouseLeft"]});
hud.input({down: ["KeyW", "Space", "ShiftRight", "MouseLeft"]});
assert.match(content(panel("cps-hud")), /1.*ЛКМ.*0.*ПКМ/);
const keys = panel("keystrokes-hud").children[0].children;
for (const id of ["w", "space", "shift", "left"]) {
  assert.equal(keys.find(key => key.dataset.key === id).classes.has("is-pressed"), true, id);
}
assert.equal(keys.find(key => key.dataset.key === "right").classes.has("is-pressed"), false);
now = 500;
hud.input({down: ["MouseRight"], clicks: {left: 0, right: 2}});
assert.match(content(panel("cps-hud")), /1.*ЛКМ.*2.*ПКМ/);
now = 1000;
interval();
assert.match(content(panel("cps-hud")), /0.*ЛКМ.*2.*ПКМ/);
hud.input(null);
assert.match(content(panel("cps-hud")), /0.*ЛКМ.*0.*ПКМ/);
for (const key of keys) assert.equal(key.classes.has("is-pressed"), false);

for (const sample of [96, 106, 113]) hud.fps(sample);
assert.match(content(panel("performance-hud")), /113.*FPS/);
assert.match(content(panel("performance-hud")), /105.*96.*113/);
now = 6000;
hud.fps(59);
assert.match(content(panel("performance-hud")), /59.*59.*59.*59/);
now = 11_000;
interval();
assert.equal(panel("performance-hud").children[1].hidden, false);
hud.fps(null);
assert.match(content(panel("performance-hud")), /Нет данных FPS/);
const metrics = panel("performance-hud").children.at(-1);
hud.processMetrics({cpuPercent: null, workingSetBytes: 768 * 1024 ** 2});
assert.equal(metrics.hidden, false);
assert.equal(metrics.children[0].hidden, true);
assert.match(content(metrics), /768 МиБ/);
hud.processMetrics({cpuPercent: 17.5, workingSetBytes: 3 * 1024 ** 3});
assert.equal(metrics.children[0].hidden, false);
assert.match(content(metrics), /17,5%.*3,0 ГиБ/);
hud.render(settings, {active: true, demo: true});
assert.equal(metrics.hidden, true);
hud.render(settings, {active: true, demo: false});
assert.equal(metrics.hidden, false);
now += 5000;
interval();
assert.equal(metrics.hidden, true);
hud.processMetrics({cpuPercent: 0, workingSetBytes: 0});
assert.equal(metrics.hidden, false);
assert.match(content(metrics), /0%.*0 МиБ/);
hud.processMetrics({cpuPercent: 101, workingSetBytes: -1});
assert.equal(metrics.hidden, true);
now = 3_723_000;
hud.session("game");
interval();
assert.match(content(panel("session-hud")), /01:02:03/);
hud.processMetrics({cpuPercent: 5, workingSetBytes: 430 * 1024 ** 2});
hud.session("new-game");
assert.equal(metrics.hidden, true);
assert.match(content(panel("session-hud")), /00:00:00/);
hud.session(null);
assert.match(content(panel("session-hud")), /—/);

hud.render(settings, {active: false, demo: false});
assert.equal(root.children[0].hidden, true);
assert.equal(interval, undefined);
console.log("Passed player HUD input, FPS, CPU/RAM telemetry, expiry, sessions, bindings, aspect and visibility.");

if (process.argv.includes("--browser")) {
  const {chromium} = require(process.env.RIM_PLAYWRIGHT);
  (async () => {
    const browser = await chromium.launch({
      executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
      headless: true,
    });
    try {
      const page = await browser.newPage({viewport: {width: 960, height: 720}});
      await page.setContent('<main id="hud"></main><style>[hidden]{display:none!important}#hud{position:fixed;inset:0}</style>');
      await page.addStyleTag({path: path.join(scripts, "player-hud.css")});
      await page.addScriptTag({path: path.join(scripts, "player-hud.js")});
      await page.evaluate(settings => {
        window.playerHud = window.createRIMVISUALSPlayerHud(document.getElementById("hud"));
        window.playerHud.render({...settings, "aspect-ratio": {enabled: true, variant: "16:9"}}, {active: true});
        window.playerHud.fps(110);
        window.playerHud.processMetrics({cpuPercent: 12.5, workingSetBytes: 4 * 1024 ** 3});
      }, settings);
      assert.match(await page.locator(".rim-player-process-details").innerText(), /12,5%[\s\S]*4,0 ГиБ/);
      const edgeSize = (edge, dimension) => page.locator(`[data-edge="${edge}"]`).evaluate((element, dimension) => element.getBoundingClientRect()[dimension], dimension);
      assert.equal(await edgeSize("top", "height"), 90);
      assert.equal(await edgeSize("left", "width"), 0);
      await page.setViewportSize({width: 960, height: 540});
      await page.evaluate(settings => window.playerHud.render(settings, {active: true}), settings);
      assert.equal(await edgeSize("top", "height"), 0);
      assert.equal(await edgeSize("left", "width"), 120);
      await page.setViewportSize({width: 380, height: 300});
      const panelBounds = await page.locator(".rim-player-panel").evaluateAll(panels => panels.map(panel => panel.getBoundingClientRect().toJSON()));
      for (const panel of panelBounds) {
        assert.ok(panel.width > 0 && panel.height > 0);
        assert.ok(panel.left >= 0 && panel.top >= 0 && panel.right <= 380 && panel.bottom <= 300);
      }
      for (const [i, a] of panelBounds.entries()) {
        for (const b of panelBounds.slice(i + 1)) {
          assert.ok(a.right <= b.left || a.left >= b.right || a.bottom <= b.top || a.top >= b.bottom);
        }
      }
      console.log("Passed Chrome geometry for horizontal and vertical bars and compact HUD panel wrapping.");
    } finally {
      await browser.close();
    }
  })().catch(error => {
    console.error(error);
    process.exitCode = 1;
  });
}
