const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const {setTimeout: delay} = require('node:timers/promises');
const test = require('node:test');
const {createServerLogState, normalizeHost, watchServerLog} = require('../outputs/RIMVISUALS-Interface/server-log.cjs');

const line = (text, thread = 'Render thread', level = 'INFO') => `[18:21:03] [${thread}/${level}]: ${text}`;
const system = text => line(`[System] [CHAT] ${text}`);
const connection = host => line(`Connecting to ${host}, 25565`);
const rules = {
  holyworld: {enabled: true, eventPrefix: 'Событие:', timerPrefix: 'Осталось:', aliases: 'holy.example'},
  funtime: {enabled: true, eventPrefix: 'Началось:', timerPrefix: 'КД:', regionPrefix: 'Регион:', aliases: 'play.example'},
};

test('trusted host boundaries and literal system messages only', () => {
  const state = createServerLogState(rules);
  assert.equal(normalizeHost(' HUB.HOLYWORLD.ME.:25565 '), 'hub.holyworld.me');
  assert.equal(normalizeHost('funtime.su:65536'), '');
  assert.equal(normalizeHost('holyworld..me'), '');
  assert.equal(normalizeHost('funtime%2esu'), '');

  for (const host of ['evilh\u200bolyworld.me', 'evilholyworld.me', 'holyworld.me.unrelated.example', 'sub.holy.example']) {
    state.consume(connection(host), 1000);
    state.consume(system('Событие: Что-то'), 1001);
    assert.equal(state.snapshot(1002).server, null);
  }
  state.consume(connection('HOLY.EXAMPLE'), 1000);
  assert.equal(state.snapshot(1000).server, 'holyworld');
  state.consume(line('[CHAT] Событие: Player chat'), 1000);
  state.consume(line('[Not Secure] [CHAT] Событие: Player chat'), 1010);
  state.consume(line('[CHAT] [System] [CHAT] Событие: Disguised player chat'), 1020);
  state.consume(line('[System] [CHAT] Событие: Wrong thread', 'Worker-1'), 1030);
  state.consume(system('Текст: Событие: Wrong prefix'), 1040);
  assert.equal(state.snapshot(1050).event, '');

  assert.deepEqual(state.consume(system('§6Событие: Вулкан'), 1100), {kind: 'event', text: 'Событие: Вулкан'});
  assert.equal(state.snapshot(1100).event, 'Вулкан');
  assert.equal(state.consume(system('Событие: Вулкан'), 1200), null);
  state.consume(connection('funtime.su'), 1250);
  assert.equal(state.snapshot(1250).event, '');
  assert.equal(state.snapshot(1250).server, 'funtime');
  state.consume(line('Client disconnected with reason: Test', 'Render thread', 'WARN'), 1300);
  assert.equal(state.snapshot(1300).server, null);
});

test('timer and region state use only literal source values and expire', () => {
  const state = createServerLogState(rules);
  state.consume(connection('play.funtime.su'), 1000);
  assert.equal(state.consume(system('Регион: Анклав'), 2000), null);
  assert.equal(state.snapshot(2000).region, 'Анклав');
  for (const message of ['КД: 1:60 Гейзер', 'КД: 86401', 'КД: 2.1', 'КД: 1:2:3', 'КД: -1']) {
    state.consume(system(message), 2000);
  }
  assert.deepEqual(state.snapshot(2000).timers, []);
  assert.deepEqual(state.consume(system('КД: 01:05 Гейзер'), 2000), {kind: 'timer', text: 'КД: 01:05 Гейзер'});
  assert.deepEqual(state.snapshot(2000).timers, [{label: 'Гейзер', remaining: 65, until: 67000}]);
  assert.equal(state.consume(system('КД: 01:05 Гейзер'), 2500), null);
  assert.deepEqual(state.snapshot(3001).timers, [{label: 'Гейзер', remaining: 64, until: 67000}]);
  state.consume(system('КД: +2'), 4000);
  assert.equal(state.snapshot(4000).timers[1].label, 'Received timer');
  assert.equal(state.snapshot(6000).timers.length, 1);
  assert.equal(state.snapshot(67000).timers.length, 0);

  state.updateRules({...rules, funtime: {...rules.funtime, notifications: false}});
  assert.equal(state.consume(system('Началось: Метеор'), 68000), null);
  assert.equal(state.snapshot(68000).event, 'Метеор');
  state.updateRules({...rules, funtime: {enabled: false}});
  assert.equal(state.snapshot(68000).server, null);
});

test('watcher starts on a bounded tail and ignores previous chat and partial lines', async () => {
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), 'rim-server-log-'));
  const log = path.join(dir, 'latest.log');
  const received = [];
  const errors = [];
  let stop;
  try {
    await fs.writeFile(log, `${'a'.repeat(70000)}\n${connection('hub.holyworld.ru')}\n${system('Событие: Старое')}\n${system('Осталось: 89 Старый')}\n${system('Событие: Част')}`);
    stop = await watchServerLog({path: log, rules, onUpdate: state => received.push(state), onError: error => errors.push(error), interval: 15});
    assert.equal(received.at(-1).server, 'holyworld');
    assert.equal(received.at(-1).event, '');
    assert.deepEqual(received.at(-1).timers, []);

    const message = Buffer.from(`ичная строка\n${system('Событие: Гейзер')}\r\n`);
    const split = message.indexOf(Buffer.from('Г')) + 1;
    await fs.appendFile(log, message.subarray(0, split));
    await delay(60);
    assert.equal(received.at(-1).event, '');
    await fs.appendFile(log, message.subarray(split));
    await until(() => received.at(-1).event === 'Гейзер');

    const fakeBoundary = `${'y'.repeat(5000)}${connection('funtime.su')}`;
    await fs.appendFile(log, `${fakeBoundary}\n${system('Началось: Не должно быть видно')}\n`);
    await delay(45);
    assert.equal(received.at(-1).server, 'holyworld');
    assert.equal(received.at(-1).event, 'Гейзер');

    const replacement = path.join(dir, 'replacement.log');
    await fs.writeFile(replacement, `${connection('play.funtime.su')}\n${system('Началось: Не восстанавливать')}\n`);
    await fs.rename(log, path.join(dir, 'rotated.log'));
    await fs.rename(replacement, log);
    await until(() => received.at(-1).server === 'funtime');
    assert.equal(received.at(-1).event, '');

    await fs.appendFile(log, `${system('Регион: База')}\n`);
    await until(() => received.at(-1).region === 'База');
    await stop();
    const finalCount = received.length;
    await fs.appendFile(log, `${system('Регион: Другая база')}\n`);
    await delay(45);
    assert.equal(received.length, finalCount);
    assert.deepEqual(errors, []);
  } finally {
    if (stop) await stop();
    for (const name of ['latest.log', 'rotated.log', 'replacement.log']) {
      await fs.rm(path.join(dir, name), {force: true});
    }
    await fs.rmdir(dir);
  }
});

async function until(predicate) {
  for (let attempt = 0; attempt < 80; attempt++) {
    if (predicate()) return;
    await delay(15);
  }
  assert.fail('no expected server log update');
}
