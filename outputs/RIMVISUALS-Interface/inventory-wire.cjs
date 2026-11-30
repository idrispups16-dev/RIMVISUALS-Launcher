const MAX_SLOTS = 36;
const MAX_LINE = 2600;
const LINE = /^\[\d{2}:\d{2}:\d{2}\] \[Render thread\/INFO\]: \[System\] \[CHAT\] RIMVISUALS FX 1 INV (OFF|[-a-z0-9_:,;]+)\r?$/;
const SLOT = /^(0|[1-9]|[12][0-9]|3[0-5]),(minecraft:[a-z0-9_]{1,48}),([1-9][0-9]?)$/;

function parseInventoryEvent(line) {
  if (typeof line !== 'string' || line.length > MAX_LINE) return null;
  const record = LINE.exec(line);
  if (!record) return null;
  if (record[1] === 'OFF') return {type: 'inventory', slots: null};
  if (record[1] === '-') return {type: 'inventory', slots: []};
  const entries = record[1].split(';');
  if (entries.length > MAX_SLOTS) return null;
  const slots = [];
  const seen = new Set();
  for (const entry of entries) {
    const part = SLOT.exec(entry);
    if (!part || part[2] === 'minecraft:air') return null;
    const slot = Number(part[1]);
    if (seen.has(slot)) return null;
    seen.add(slot);
    slots.push({slot, id: part[2], count: Number(part[3])});
  }
  return {type: 'inventory', slots: slots.sort((first, second) => first.slot - second.slot)};
}

module.exports = {parseInventoryEvent};
