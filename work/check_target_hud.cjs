const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const sources = path.resolve(__dirname, '../outputs/RIMVISUALS-Interface');
const {parseTargetEvent} = require(path.join(sources, 'target-wire.cjs'));
const log = payload => `[17:21:45] [Render thread/INFO]: [System] [CHAT] RIMVISUALS FX 1 TGT ${payload}`;

test('target wire validates one system frame and only safe public values', () => {
  assert.deepEqual(parseTargetEvent(log('OFF')), {type: 'target', target: null});
  assert.deepEqual(parseTargetEvent(log('minecraft:zombie 135 200 24 -33 64 28\r')), {
    type: 'target', target: {id: 'minecraft:zombie', health: 13.5, maxHealth: 20, distance: 2.4, x: -33, y: 64, z: 28},
  });
  assert.equal(parseTargetEvent(log('unknown 0 10240 50 -30000000 0 30000000')).target.maxHealth, 1024);
  for (const malformed of [
    'minecraft:player 100 200 10 0 0 0', 'mod:zombie 100 200 10 0 0 0', 'Friendly Cow 100 200 10 0 0 0',
    'minecraft:cow 100 0 10 0 0 0', 'minecraft:cow 10241 200 10 0 0 0', 'minecraft:cow 100 10241 10 0 0 0',
    'minecraft:cow 100 200 51 0 0 0', 'minecraft:cow 100 200 10 -30000001 0 0', 'minecraft:cow 100 200 10 -0 0 0',
    'minecraft:cow 0100 200 10 0 0 0', 'minecraft:cow 100 200 10 0 0 0\n', 'minecraft:cow 100 200 10 0 0 0 extra',
    'minecraft:<img> 100 200 10 0 0 0', `minecraft:${'x'.repeat(200)} 100 200 10 0 0 0`,
  ]) assert.equal(parseTargetEvent(log(malformed)), null, malformed);
  assert.equal(parseTargetEvent(log('OFF').replace('[System] ', '')), null);
  assert.equal(parseTargetEvent(log('OFF').replace('[System]', '[Not Secure]')), null);
  assert.equal(parseTargetEvent(log('OFF').replace('Render thread', 'Worker-Main-1')), null);
});

class Element {
  children = [];
  style = {};
  attributes = new Map();

  append(...children) { this.children.push(...children); }
  setAttribute(name, value) { this.attributes.set(name, value); }
}

test('target renderer shows exact metrics and clears on scope loss', () => {
  const window = {};
  const root = new Element();
  vm.runInNewContext(fs.readFileSync(path.join(sources, 'target-hud.js'), 'utf8'), {
    window, document: {createElement: () => new Element()},
  });
  const hud = window.createRIMVISUALSTargetHud(root);
  const [panel] = root.children;
  const [header, meter, footer] = panel.children;
  const first = parseTargetEvent(log('minecraft:iron_golem 750 1000 24 -33 64 28')).target;
  assert.equal(panel.hidden, true);
  assert.equal(hud.update(first), true);
  assert.equal(panel.hidden, true);
  hud.enable(true);
  assert.equal(panel.hidden, false);
  assert.equal(header.children[0].textContent, 'Iron golem');
  assert.equal(header.children[1].textContent, '75 / 100 HP');
  assert.equal(meter.children[0].style.width, '75%');
  assert.equal(meter.attributes.get('aria-valuenow'), '75');
  assert.equal(footer.children[0].textContent, '2,4 м');
  assert.equal(footer.children[1].textContent, 'XYZ -33 / 64 / 28');
  assert.equal(hud.update({...first, id: '<img>'}), false);
  assert.equal(header.children[0].textContent, 'Iron golem');

  hud.visible(false);
  assert.equal(hud.update({...first, id: 'unknown', health: 150}), true);
  assert.equal(panel.hidden, true);
  hud.visible(true);
  assert.equal(header.children[0].textContent, 'Существо');
  assert.equal(meter.children[0].style.width, '100%');
  assert.equal(hud.update(parseTargetEvent(log('OFF')).target), true);
  assert.equal(panel.hidden, true);
  assert.equal(footer.children[1].textContent, '');
  hud.update(first);
  hud.enable(false);
  hud.enable(true);
  assert.equal(panel.hidden, true);
  hud.reset();
  assert.equal(panel.hidden, true);
});
