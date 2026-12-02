// Step-by-step diagnostics for the right Shift chain. One line per step, capped file size.
const { appendFileSync, statSync, truncateSync } = require("node:fs");

function createTrace(file, limit = 200000, now = () => new Date()) {
  return function trace(step, data = {}) {
    const line = `${now().toISOString()} ${step} ${JSON.stringify(data)}`;
    console.log("RIMVISUALS trace:", step, JSON.stringify(data));
    try {
      if (file) {
        try { if (statSync(file).size > limit) truncateSync(file, 0); } catch {}
        appendFileSync(file, line + "\n");
      }
    } catch {}
    return line;
  };
}

module.exports = {createTrace};
