const LINE = /^\[\d{2}:\d{2}:\d{2}\] \[Render thread\/INFO\]: \[System\] \[CHAT\] RIMVISUALS FX 1 TGT (OFF|[ a-z0-9_:\-]+)\r?$/;
const METRICS = /^(unknown|minecraft:[a-z0-9_]{1,48}) (0|[1-9]\d{0,4}) ([1-9]\d{0,4}) (0|[1-9]\d?) (0|-?[1-9]\d{0,7}) (0|-?[1-9]\d{0,7}) (0|-?[1-9]\d{0,7})$/;
const MAX_COORD = 30_000_000;

function parseTargetEvent(line) {
  if (typeof line !== 'string' || line.length > 192) return null;
  const record = LINE.exec(line);
  if (!record) return null;
  if (record[1] === 'OFF') return {type: 'target', target: null};
  const values = METRICS.exec(record[1]);
  if (!values || values[1] === 'minecraft:player') return null;
  const [, id, ...digits] = values;
  const [health, maxHealth, distance, x, y, z] = digits.map(Number);
  if (health > 10_240 || maxHealth > 10_240 || distance > 50 ||
      [x, y, z].some(value => Math.abs(value) > MAX_COORD)) return null;
  return {type: 'target', target: {id, health: health / 10, maxHealth: maxHealth / 10, distance: distance / 10, x, y, z}};
}

module.exports = {parseTargetEvent};
