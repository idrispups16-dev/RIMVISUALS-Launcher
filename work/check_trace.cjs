const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {createTrace} = require("../outputs/RIMVISUALS-Interface/trace.cjs");

test("trace writes one line per step and caps the file", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "rim-trace-"));
  const file = path.join(dir, "d.log");
  const log = console.log; console.log = () => {};
  try {
    const trace = createTrace(file, 300, () => new Date(0));
    trace("shift", {result:"toggle"});
    trace("toggle-sent", {});
    assert.equal(fs.readFileSync(file, "utf8").trim().split("\n").length, 2);
    for (let i = 0; i < 20; i++) trace("x", {i});
    assert.ok(fs.statSync(file).size < 700);
    assert.equal(createTrace(null)("only-console", {}).includes("only-console"), true);
  } finally { console.log = log; }
});
