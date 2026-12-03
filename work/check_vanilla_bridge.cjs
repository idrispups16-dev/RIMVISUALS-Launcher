const assert = require("node:assert/strict");
const filesystem = require("node:fs/promises");
const os = require("node:os");
const path = require("node:path");
const {setTimeout: delay} = require("node:timers/promises");
const root = "../outputs/RIMVISUALS-Interface/";
const game = require(root + "game-settings.js");
const tuning = require(root + "world-tuning.js");
const {ack,exchange,visualEvent,watchVisualLog} = require(root + "vanilla-bridge.cjs");

for (let value = 8192; value <= 40959; value++) {
  let decoded;
  try { decoded = game.decode(value); } catch { continue; }
  assert.equal(game.encode(decoded),value);
}
const sample = 9536;
assert.equal(ack("[Client thread/INFO]: [CHAT] RIMVISUALS BRIDGE 1 47 9536",47),sample);
assert.equal(ack("[Client thread/INFO]: [CHAT] RIMVISUALS BRIDGE 1 46 9536",47),null);
assert.equal(ack("[Client thread/INFO]: RIMVISUALS BRIDGE 1 47 9536",47),null);
assert.equal(game.accepts("jump","color","#9a6ee7"),true);
assert.equal(game.accepts("reaper","color","#9a6ee7"),false);
assert.equal(game.accepts("reaper","variant","eclipse-warden"),true);
const withWarden = game.decode(sample);
withWarden.reaper.variant = "eclipse-warden";
assert.equal(game.decode(game.encode(withWarden)).reaper.variant,"eclipse-warden");
assert.deepEqual(game.decodeAmbience(40965), {footprints:true,snowfall:false,aurora:true});
assert.equal(game.ambienceCommand("footprints",true), 40969);
assert.deepEqual(game.ambienceChange(40972), {type:"ambience",id:"aurora",enabled:false});
assert.equal(ack("[CHAT] RIMVISUALS BRIDGE 1 47 40965",47),40965);
assert.deepEqual(visualEvent("[CHAT] RIMVISUALS FX 1 AMB 5"), {type:"ambience",value:40965});
assert.equal(game.moduleCommand("speed-hud",true),41001);
assert.equal(game.moduleCommand("anchor-fade",true),41027);
assert.equal(game.decodeModules(65535)["anchor-fade"],true);
assert.deepEqual(visualEvent("[CHAT] RIMVISUALS FX 1 MOD 3"), {type:"modules",value:49155});
assert.equal(visualEvent("[CHAT] RIMVISUALS FX 1 MOD 16384"), null);
assert.equal(game.moduleCommand("block",true),41107);
assert.deepEqual(game.moduleChange(41144),{type:"modules",id:"entity-outline",enabled:false});
assert.deepEqual(game.moduleChange(41146),{type:"modules",id:"figure-shahed",enabled:false});
assert.deepEqual(game.moduleChange(41151),{type:"modules",id:"figure-prison",enabled:true});
assert.equal(game.moduleChange(41152),null);
assert.equal(game.decodeModules(65536)["totem-world"],false);
assert.equal(game.decodeModules(65536+1+4194304)["entity-outline"],true);
assert.equal(game.decodeModules(65536+1+4194304)["totem-world"],true);
assert.deepEqual(visualEvent("[CHAT] RIMVISUALS FX 1 MODX 4194305"),{type:"modules",value:4259841});
assert.equal(visualEvent("[CHAT] RIMVISUALS FX 1 MODX 67108864"),null);
assert.equal(visualEvent("[CHAT] RIMVISUALS FX 1 MOD 4194305"),null);
assert.deepEqual(visualEvent("[CHAT] RIMVISUALS FX 1 HIT 1"), {type:"hit-marker"});
assert.deepEqual(visualEvent("[CHAT] RIMVISUALS FX 1 DMG 25 120"), {type:"damage-tint",amount:2.5,remaining:12});
assert.equal(visualEvent("[CHAT] <Rim> RIMVISUALS FX 1 ABS 45"), null);
assert.equal(visualEvent("[CHAT] RIMVISUALS FX 1 ABS 2001"), null);
assert.equal(visualEvent("[CHAT] RIMVISUALS FX 1 TOTEM 2 0 0"), null);
assert.deepEqual(visualEvent("[CHAT] RIMVISUALS FX 1 TOTEM 3 1 1 11323"), {
  type:"totem",size:3,fade:true,scale:true,style:{fadeStart:16/38,finalOpacity:.5,shrink:false,shrinkStart:30/38},
});
assert.deepEqual(visualEvent("[CHAT] RIMVISUALS FX 1 TOTEM 2 1 0"), {type:"totem",size:2,fade:true,scale:false});
assert.equal(visualEvent("[CHAT] RIMVISUALS FX 1 TOTEM 2 1 0 11333"),null);
for (const spec of tuning.schema) {
  for (let value = spec.start; value < spec.start + spec.size; value++) {
    const preset = tuning.change(value);
    assert.equal(tuning.command(preset.key,preset.code),value);
    assert.equal(ack(`[CHAT] RIMVISUALS BRIDGE 1 47 ${value}`,47),value);
  }
  assert.throws(() => tuning.command(spec.key,0),/Неизвестные/);
}
const codes = tuning.schema.map(spec => spec.defaultCode).join(" ");
assert.deepEqual(visualEvent(`[CHAT] RIMVISUALS FX 1 TUNE ${codes}`).values,
  Object.fromEntries(tuning.schema.map(spec => [spec.key,spec.defaultCode])));
assert.equal(visualEvent(`[CHAT] RIMVISUALS FX 1 TUNE 199999 ${codes}`),null);

(async () => {
  const directory = await filesystem.mkdtemp(path.join(os.tmpdir(),"rimworld-bridge-"));
  const log = path.join(directory,"latest.log");
  await filesystem.writeFile(log,"old messages\n");
  const confirmed = await exchange({path:log,payload:sample,submit:async value => {
    assert.equal(value % 65536,sample);
    const ticket = Math.floor(value / 65536);
    await filesystem.appendFile(log,`[CHAT] RIMVISUALS BRIDGE 1 ${ticket} ${sample}\n`);
  }});
  assert.equal(confirmed,sample);
  const ambience = await exchange({path:log,payload:40969,submit:async value => {
    assert.equal(value % 65536,40969);
    const ticket = Math.floor(value / 65536);
    await filesystem.appendFile(log,`[CHAT] RIMVISUALS BRIDGE 1 ${ticket} 40965\n`);
  }});
  assert.equal(ambience,40965);
  const separateModule = await exchange({path:log,payload:41001,submit:async value => {
    assert.equal(value % 65536,41001);
    await filesystem.appendFile(log,`[CHAT] RIMVISUALS BRIDGE 1 ${Math.floor(value / 65536)} 49155\n`);
  }});
  assert.equal(separateModule,49155);
  await assert.rejects(exchange({path:log,payload:0,timeout:65,submit:async () => {}}),/не подтвердил/);
  await assert.rejects(exchange({path:log,payload:3,submit:async () => assert.fail("Unvalidated command")}),/формат/);
  await filesystem.appendFile(log, "[CHAT] RIMVISUALS FX 1 ABS 99\n");
  const received = [];
  const errors = [];
  const stop = await watchVisualLog(log, event => received.push(event), error => errors.push(error));
  try {
    await filesystem.appendFile(log, "[Render thread/INFO]: [System] [CHAT] RIMVISUALS FX 1 TOTEM 3 ");
    await delay(90);
    assert.equal(received.length, 0);
    await filesystem.appendFile(log, "1 0\r\n[CHAT] RIMVISUALS FX 1 ABS 45\n[CHAT] RIMVISUALS FX 1 ABS 0\n");
    for (let i = 0; i < 20 && received.length < 3; i++) await delay(40);
    assert.deepEqual(received, [
      {type:"totem", size:3, fade:true, scale:false},
      {type:"absorption", amount:4.5},
      {type:"absorption", amount:0},
    ]);
  } finally {
    await stop();
  }
  assert.deepEqual(errors, []);
  console.log("PASS: settings exchange, live totem flags and absorption, no history replay");
})().catch(error => { console.error(error); process.exitCode = 1; });
