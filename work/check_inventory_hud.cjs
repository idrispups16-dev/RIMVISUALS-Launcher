const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const sources = path.resolve(__dirname, '../outputs/RIMVISUALS-Interface');
const {parseInventoryEvent} = require(path.join(sources, 'inventory-wire.cjs'));
const log = payload => `[16:36:12] [Render thread/INFO]: [System] [CHAT] RIMVISUALS FX 1 INV ${payload}`;

test('only exact bounded inventory system records are accepted', () => {
  assert.deepEqual(parseInventoryEvent(log('-')), {type: 'inventory', slots: []});
  assert.deepEqual(parseInventoryEvent(log('OFF')), {type: 'inventory', slots: null});
  assert.deepEqual(parseInventoryEvent(log('35,minecraft:copper_ingot,64;0,minecraft:mace,1\r')), {
    type: 'inventory', slots: [{slot: 0, id: 'minecraft:mace', count: 1}, {slot: 35, id: 'minecraft:copper_ingot', count: 64}],
  });
  const full = Array.from({length: 36}, (_, slot) => `${slot},minecraft:${'a'.repeat(48)},99`).join(';');
  assert.equal(parseInventoryEvent(log(full)).slots.length, 36);
  for (const invalid of [
    '', '9,minecraft:oak_log,0', '9,minecraft:oak_log,100', '36,minecraft:stone,1',
    '01,minecraft:oak_log,1', '9,minecraft:oak_log,01', '9,mod:wood,1', '9,minecraft:air,1',
    '9,minecraft:oak_log,1;9,minecraft:oak_log,2', '9,minecraft:oak_log,1;',
    '9,minecraft:oak_log,1,Custom name', '9,minecraft:<img>,1', '9,minecraft:oak_log,1\n',
    `${full};0,minecraft:stone,1`, `0,minecraft:${'a'.repeat(3000)},1`,
  ]) assert.equal(parseInventoryEvent(log(invalid)), null, invalid.slice(0, 140));
  assert.equal(parseInventoryEvent(log('-').replace('[System] ', '')), null);
  assert.equal(parseInventoryEvent(log('-').replace('[System] ', '[Not Secure] ')), null);
  assert.equal(parseInventoryEvent(log('-').replace('Render thread', 'Worker-Main-1')), null);
  assert.equal(parseInventoryEvent(log('-').replace('FX 1', 'FX 2')), null);
});

class Element {
  children = [];
  dataset = {};
  attributes = new Map();

  append(...children) { this.children.push(...children); }
  hasAttribute(name) { return this.attributes.has(name); }
  setAttribute(name, value) { this.attributes.set(name, value); }
  toggleAttribute(name, value) {
    if (value) this.attributes.set(name, '');
    else this.attributes.delete(name);
  }
}

test('renderer stages early data and updates 27 or 36 real slots', () => {
  const window = {};
  const root = new Element();
  vm.runInNewContext(fs.readFileSync(path.join(sources, 'inventory-hud.js'), 'utf8'), {
    window, document: {createElement: () => new Element()},
  });
  const hud = window.createRIMVISUALSInventoryHud(root);
  const [panel] = root.children;
  const [header, main, hotbar] = panel.children;
  assert.equal(main.children.length, 27);
  assert.equal(hotbar.children.length, 9);
  assert.equal(panel.hidden, true);

  const baseline = parseInventoryEvent(log('0,minecraft:mace,1;9,minecraft:oak_log,32;35,minecraft:torch,3')).slots;
  assert.equal(hud.update(baseline), true);
  assert.equal(panel.hidden, true);
  hud.enable(true);
  assert.equal(panel.hidden, false);
  assert.equal(hotbar.hidden, true);
  assert.equal(header.children[1].textContent, '2 / 27');
  assert.equal(main.children[0].children[0].textContent, 'oak log');
  assert.equal(main.children[0].children[1].textContent, '32');
  assert.equal(main.children[26].attributes.get('aria-label'), 'torch × 3');

  hud.includeHotbar(true);
  assert.equal(hotbar.hidden, false);
  assert.equal(hotbar.children[0].attributes.get('aria-label'), 'mace × 1');
  assert.equal(header.children[1].textContent, '3 / 36');
  hud.visible(false);
  assert.equal(panel.hidden, true);
  assert.equal(hud.update(parseInventoryEvent(log('9,minecraft:oak_log,12')).slots), true);
  hud.visible(true);
  assert.equal(panel.hidden, false);
  assert.equal(main.children[0].children[1].textContent, '12');
  assert.equal(main.children[26].hasAttribute('data-filled'), false);
  assert.equal(hud.update([{slot: 9, id: '<script>', count: 3}]), false);
  assert.equal(main.children[0].children[1].textContent, '12');

  assert.equal(hud.update(parseInventoryEvent(log('OFF')).slots), true);
  assert.equal(panel.hidden, true);
  hud.update(parseInventoryEvent(log('-')).slots);
  assert.equal(panel.hidden, false);
  assert.equal(header.children[1].textContent, '0 / 36');
  hud.enable(false);
  hud.enable(true);
  assert.equal(panel.hidden, true);
  hud.reset();
  assert.equal(panel.hidden, true);
});
