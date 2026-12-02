// Module table: channel of each ClickGUI module and what is actually verified (tests only here).
const fs = require("node:fs");
const path = require("node:path");
const dir = path.join(__dirname, "..", "outputs", "RIMVISUALS-Interface");
const source = fs.readFileSync(path.join(dir, "interface.js"), "utf8").replace(/\r/g, "");
const settings = require(path.join(dir, "game-settings.js"));
const eventVisuals = new Set(["hit-marker", "damage-tint", "golden-apple-glow", "totem"]);
const modules = [...source.matchAll(/^    (\{id: "[^\n]*\}),?$/gm)].map(match => new Function("return " + match[1])());
const rows = modules.map(module => {
  const world = Boolean(module.worldMenu || module.ambience || eventVisuals.has(module.id) ||
    settings.isWorldModule(module.id) || settings.accepts(module.id, "enabled", true));
  let channel;
  if (module.preset) channel = "Ресурс-пак (экспорт из ClickGUI)";
  else if (module.camera) channel = "Профиль Minecraft (options.txt)";
  else if (world) channel = "Датапак в мире";
  else if (module.ui || module.ambient || module.audio) channel = "Оверлей поверх окна";
  else channel = "Только предпросмотр";
  return {id: module.id, name: module.name, category: module.category, channel, variants: (module.variants || []).map(v => v[1])};
});
fs.writeFileSync(process.argv[2] || path.join(__dirname, "module_table.json"), JSON.stringify(rows, null, 1));
console.log(rows.length, "modules");
const counts = {};
for (const row of rows) counts[row.channel] = (counts[row.channel] || 0) + 1;
console.log(counts);
