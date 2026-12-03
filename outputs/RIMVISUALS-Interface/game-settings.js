(() => {
  "use strict";

  const effects = ["jump", "blood", "hit", "mace", "reaper", "trails"];
  const models = [null,"rabbit","timber","teal","wanderer"];
  const figures = [null,"reaper","sentinel","eclipse-warden"];
  // Extra Kill Effect figures are world-module flags in the game, not part of the packed config.
  const extraFigures = ["shahed","ovulation","prison"];
  const extraFigureId = name => `figure-${name}`;
  const palettes = [null,"#bce4d5","#ee7947","#9a6ee7"];
  const ambienceBase = 40960;
  const ambienceIds = ["footprints", "snowfall", "aurora"];
  const moduleBase = 49152;
  const moduleCommandBase = 41000;
  const moduleIds = ["speed-hud", "armor-hud", "potion-hud", "inventory-hud", "cooldowns", "notifications", "local-markers",
    "hit-marker", "damage-tint", "sword-trails", "explosion-effects", "crystal-scale", "crystal-fade", "anchor-fade"];
  const worldModuleBase = 65536;
  const worldModuleCommandBase = 41100;
  const worldModuleIds = ["totem-world", "apple", "tnt-label", "block", "target-hud", "target", "item-highlighter",
    "critical-particles", "sharpness-particles", "damage-particles", "pearl-trails", "projectile-trails", "totem-bar",
    "saturation-hud", "low-hp", "compass", "totem-fade", "totem-scale", "tnt-timer", "xyz-hud", "target-last",
    "visual-hitbox", "entity-outline", "figure-shahed", "figure-ovulation", "figure-prison"];

  function decodeAmbience(value) {
    if (!Number.isInteger(value) || value < ambienceBase || value > ambienceBase + 7) {
      throw new Error("Игра не вернула настройки атмосферы.");
    }
    return Object.fromEntries(ambienceIds.map((id, index) => [id, Boolean((value - ambienceBase) & (1 << index))]));
  }

  function ambienceCommand(id, enabled) {
    const index = ambienceIds.indexOf(id);
    if (index < 0 || typeof enabled !== "boolean") throw new Error("Неизвестный визуал атмосферы.");
    return ambienceBase + 8 + index * 2 + Number(enabled);
  }

  function ambienceChange(value) {
    if (!Number.isInteger(value) || value < ambienceBase + 8 || value > ambienceBase + 13) return null;
    const action = value - ambienceBase - 8;
    return {type:"ambience", id:ambienceIds[action >> 1], enabled:Boolean(action & 1)};
  }

  function decodeModules(value) {
    const extended = value >= worldModuleBase;
    const base = extended ? worldModuleBase : moduleBase;
    const ids = extended ? worldModuleIds : moduleIds;
    if (!Number.isInteger(value) || value < base || value >= base + (1 << ids.length)) {
      throw new Error("Игра не вернула состояние модулей.");
    }
    return Object.fromEntries(ids.map((id, index) => [id, Boolean((value - base) & (1 << index))]));
  }

  function moduleCommand(id, enabled) {
    const extended = worldModuleIds.includes(id);
    const index = (extended ? worldModuleIds : moduleIds).indexOf(id);
    if (index < 0 || typeof enabled !== "boolean") throw new Error("Неизвестный игровой модуль.");
    return (extended ? worldModuleCommandBase : moduleCommandBase) + index * 2 + Number(enabled);
  }

  function moduleChange(value) {
    const extended = value >= worldModuleCommandBase;
    const action = value - (extended ? worldModuleCommandBase : moduleCommandBase);
    const ids = extended ? worldModuleIds : moduleIds;
    if (!Number.isInteger(value) || action < 0 || action >= ids.length * 2) return null;
    return {type:"modules", id:ids[action >> 1], enabled:Boolean(action & 1)};
  }

  function decode(value) {
    if (!Number.isInteger(value) || value < 8192 || value > 40959) throw new Error("Игра вернула неизвестный формат настроек.");
    const model = models[(value >> 10) & 7];
    const figure = figures[(value >> 8) & 3];
    const color = palettes[(value >> 6) & 3];
    const flags = value >> 13;
    if (!model || !figure || !color || flags < 1 || flags > 4) throw new Error("Игра вернула недоступный вариант настроек.");
    const settings = Object.fromEntries(effects.map((id,index) => [id, {enabled:!(value & (1 << index))}]));
    Object.assign(settings.jump,{color});
    Object.assign(settings.reaper,{variant:figure});
    settings.rabbit = {enabled:flags % 2 === 0, variant:model};
    settings.hat = {enabled:flags >= 3};
    return settings;
  }

  function encode(settings) {
    const value = ((1 + Number(settings.rabbit.enabled) + 2 * Number(settings.hat.enabled)) << 13)
      | (models.indexOf(settings.rabbit.variant) << 10)
      | ((extraFigures.includes(settings.reaper.variant) ? 1 : figures.indexOf(settings.reaper.variant)) << 8)
      | (palettes.indexOf(settings.jump.color) << 6)
      | effects.reduce((flags,id,index) => flags | (Number(!settings[id].enabled) << index), 0);
    decode(value);
    return value;
  }

  function accepts(id, field, value) {
    if (field === "enabled") return (effects.includes(id) || id === "rabbit" || id === "hat") && typeof value === "boolean";
    if (field === "variant") return (id === "rabbit" && models.slice(1).includes(value)) || (id === "reaper" && (figures.slice(1).includes(value) || extraFigures.includes(value)));
    return field === "color" && id === "jump" && palettes.slice(1).includes(value);
  }

  // The figure the game will use: an enabled extra-figure flag wins over the packed config.
  function currentFigure(settings, modules) {
    return extraFigures.find(name => modules?.[extraFigureId(name)] === true) ?? settings.reaper.variant;
  }

  const api = Object.freeze({decode,encode,accepts,extraFigures,extraFigureId,currentFigure,palettes,ambienceBase,decodeAmbience,ambienceCommand,ambienceChange,
    moduleBase,worldModuleBase,decodeModules,moduleCommand,moduleChange,isWorldModule:id => moduleIds.includes(id) || worldModuleIds.includes(id),
    isAmbience:id => ambienceIds.includes(id)});
  if (typeof module === "object" && module.exports) module.exports = api;
  else window.rimGameSettings = api;
})();
