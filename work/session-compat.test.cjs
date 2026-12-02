const test = require("node:test");
const assert = require("node:assert");
const {autoSelectOnShift, compatibility, lossReason, supportsWorld} = require("../outputs/RIMVISUALS-Interface/session-compat.cjs");

const game = (version, extra = {}) => ({id:"7", pid:70, version, singleplayer:true, ...extra});

test("any version connects as overlay", () => {
  for (const v of ["1.21.11","1.21.4","1.8.9","25w14a","1.20.1"]) assert.equal(compatibility(game(v)).overlay, true);
});
test("effects only where a pack exists, reason is given otherwise", () => {
  assert.equal(supportsWorld(game("1.21.11")), true);
  assert.equal(supportsWorld(game("1.21.11",{singleplayer:false})), false);
  assert.match(compatibility(game("1.21.11",{singleplayer:false})).reason, /одиночн/);
  assert.match(compatibility(game("1.21.4")).reason, /1\.21\.11/);
  assert.match(compatibility(game("1.20.1")).reason, /1\.20\.1/);
});
test("first right Shift selects the foreground game without CONNECT", () => {
  const g = game("1.20.1");
  const next = {id:"7", active:true, playing:[[],0,0], toggle:1};
  assert.equal(autoSelectOnShift(next, {toggle:0}, [g], null), g);
  assert.equal(autoSelectOnShift(next, {toggle:0}, [g], "7"), undefined);
  assert.equal(autoSelectOnShift({...next, toggle:0}, {toggle:0}, [g], null), undefined);
  assert.equal(autoSelectOnShift({...next, playing:null}, {toggle:0}, [g], null), undefined);
});
test("loss reasons", () => {
  const old = game("1.21.11");
  assert.match(lossReason(old, [{...old, pid:71}]), /перезапущен/);
  assert.match(lossReason(old, []), /закрыто/);
  assert.match(lossReason(old, [{id:"9", pid:90, version:"1.21.11"}]), /другой запуск/);
  assert.equal(lossReason(old, [old]), "");
});
