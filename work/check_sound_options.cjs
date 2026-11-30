const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const {test} = require("node:test");
const {readSoundLevels, writeSoundLevels} = require("../outputs/RIMVISUALS-Interface/game-options.cjs");

test("profile sound saves only selected vanilla categories", async () => {
  const dir = await fs.mkdtemp(path.resolve("work/fx043-sound-"));
  const file = path.join(dir,"options.txt");
  const source = "\uFEFFversion:4671\r\nlang:ru_ru\r\nsoundCategory_master:1.0\r\nsoundCategory_music:0.333\r\nsoundCategory_hostile:0.8\r\nsoundCategory_ui:0.91\r\nbobView:true\r\n";
  await fs.writeFile(file,source);
  const original = await readSoundLevels(file);
  assert.deepEqual(original.values,{master:100,music:33,hostile:80,ui:91});
  await assert.rejects(writeSoundLevels(file,original.token,{music:50},() => false),/Закрой Minecraft/);
  await assert.rejects(writeSoundLevels(file,original.token,{damageTiltStrength:50},() => true),/категории/);
  await assert.rejects(writeSoundLevels(file,original.token,{wind:99},() => true),/категории/);
  await assert.rejects(writeSoundLevels(file,original.token,{weather:50},() => true),/категории/);
  const saved = await writeSoundLevels(file,original.token,{master:0,hostile:95},() => true);
  const expected = source.replace("master:1.0","master:0.0").replace("hostile:0.8","hostile:0.95");
  assert.equal(await fs.readFile(file,"utf8"),expected);
  assert.deepEqual(saved.values,{master:0,music:33,hostile:95,ui:91});
  assert.deepEqual(await fs.readdir(dir),["options.txt"]);
  await assert.rejects(writeSoundLevels(file,original.token,{music:50},() => true),/Minecraft изменил настройки/);
  await fs.writeFile(file,source + "soundCategory_music:0.6\r\n");
  await assert.rejects(readSoundLevels(file),/категории/);
});
