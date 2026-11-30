const { open } = require("node:fs/promises");
const { randomInt } = require("node:crypto");
const { setTimeout: delay } = require("node:timers/promises");
const game = require("./game-settings.js");
const tuning = require("./world-tuning.js");
const { parseInventoryEvent } = require("./inventory-wire.cjs");
const { parseTargetEvent } = require("./target-wire.cjs");

const BASE = 65536;

function ack(line, ticket) {
  const match = line.match(/\[CHAT\]\s+RIMVISUALS BRIDGE 1 (\d+) (\d+)\s*$/);
  if (!match || Number(match[1]) !== ticket) return null;
  const value = Number(match[2]);
  if (tuning.change(value)) return value;
  if (value < game.ambienceBase) game.decode(value);
  else if (value < game.moduleBase) game.decodeAmbience(value);
  else game.decodeModules(value);
  return value;
}

async function exchange({path, payload, submit, valid = () => true, timeout = 2400}) {
  if (payload !== 0 && !game.ambienceChange(payload) && !game.moduleChange(payload) && !tuning.change(payload)) game.decode(payload);
  const handle = await open(path, "r");
  const ticket = randomInt(1, 32768);
  try {
    let offset = (await handle.stat()).size;
    const buffer = Buffer.alloc(8192);
    let trailing = "";
    await submit(ticket * BASE + payload);
    const deadline = Date.now() + timeout;
    while (Date.now() < deadline && valid()) {
      const {bytesRead} = await handle.read(buffer, 0, buffer.length, offset);
      if (!bytesRead) {
        await delay(45);
        continue;
      }
      offset += bytesRead;
      const lines = (trailing + buffer.subarray(0, bytesRead).toString("utf8")).split("\n");
      trailing = lines.pop().slice(-4096);
      for (const line of lines) {
        const result = ack(line, ticket);
        if (result !== null) return result;
      }
    }
    throw new Error("Мир не подтвердил команду. Проверь датапак и выбранный профиль.");
  } finally {
    await handle.close();
  }
}

function visualEvent(line) {
  const inventory = parseInventoryEvent(line);
  if (inventory) return inventory;
  const target = parseTargetEvent(line);
  if (target) return target;
  const presets = tuning.readSnapshot(line);
  if (presets) return presets;
  const totem = line.match(/\[CHAT\]\s+RIMVISUALS FX 1 TOTEM ([1-3]) ([01]) ([01])(?: 1([1-3])([1-3])([12])([1-3]))?\s*$/);
  if (totem && (totem[2] === "1" || totem[3] === "1")) {
    const event = {type:"totem", size:Number(totem[1]), fade:totem[2] === "1", scale:totem[3] === "1"};
    if (totem[4]) {
      const stages = [16/38,24/38,30/38];
      event.style = {fadeStart:stages[Number(totem[4])-1], finalOpacity:[0,.25,.5][Number(totem[5])-1],
        shrink:totem[6] === "1", shrinkStart:stages[Number(totem[7])-1]};
    }
    return event;
  }
  const absorption = line.match(/\[CHAT\]\s+RIMVISUALS FX 1 ABS (\d{1,4})\s*$/);
  if (absorption && Number(absorption[1]) <= 2000) return {type:"absorption", amount:Number(absorption[1]) / 10};
  const ambience = line.match(/\[CHAT\]\s+RIMVISUALS FX 1 AMB ([0-7])\s*$/);
  if (ambience) return {type:"ambience", value:game.ambienceBase + Number(ambience[1])};
  const modules = line.match(/\[CHAT\]\s+RIMVISUALS FX 1 (MODX?) (\d{1,7})\s*$/);
  if (modules) {
    const base = modules[1] === "MODX" ? game.worldModuleBase : game.moduleBase;
    const value = base + Number(modules[2]);
    if (base === game.moduleBase && value >= game.worldModuleBase) return null;
    try { game.decodeModules(value); }
    catch { return null; }
    return {type:"modules", value};
  }
  if (/\[CHAT\]\s+RIMVISUALS FX 1 HIT 1\s*$/.test(line)) return {type:"hit-marker"};
  const damage = line.match(/\[CHAT\]\s+RIMVISUALS FX 1 DMG ([1-9]\d{0,3}) (\d{1,4})\s*$/);
  if (damage && Number(damage[1]) <= 2000 && Number(damage[2]) <= 2000) {
    return {type:"damage-tint", amount:Number(damage[1]) / 10, remaining:Number(damage[2]) / 10};
  }
  return null;
}

async function watchVisualLog(path, onVisual, onError) {
  const handle = await open(path, "r");
  let offset;
  try {
    offset = (await handle.stat()).size;
  } catch (error) {
    await handle.close();
    throw error;
  }
  const buffer = Buffer.alloc(8192);
  const controller = new AbortController();
  const {signal} = controller;
  let trailing = "";
  const finished = (async () => {
    try {
      while (!signal.aborted) {
        if ((await handle.stat()).size < offset) throw new Error("Журнал Minecraft был сброшен.");
        const {bytesRead} = await handle.read(buffer, 0, buffer.length, offset);
        if (!bytesRead) {
          await delay(70, null, {signal});
          continue;
        }
        offset += bytesRead;
        const lines = (trailing + buffer.subarray(0, bytesRead).toString("utf8")).split("\n");
        trailing = lines.pop().slice(-4096);
        for (const line of lines) {
          if (signal.aborted) break;
          const event = visualEvent(line);
          if (event) onVisual(event);
        }
      }
    } catch (error) {
      if (!signal.aborted) onError(error);
    } finally {
      await handle.close();
    }
  })();
  return () => {
    controller.abort();
    return finished;
  };
}

module.exports = {ack, exchange, visualEvent, watchVisualLog};
