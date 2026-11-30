const { createHash, randomUUID } = require("node:crypto");
const { open, readFile, rename, rm, stat } = require("node:fs/promises");
const path = require("node:path");

const FILENAME = "options.txt";
const DATA_VERSION = "4671";
const LIMIT = 1024 * 1024;
const CAMERA = /^damageTiltStrength:([^\r\n]*)/gm;
const VOLUME = /^soundCategory_(master|music|record|weather|block|hostile|neutral|player|ambient|voice|ui):([^\r\n]*)/gm;
const QUICK_ACTIONS = /^key_key\.quickActions:([^\r\n]*)/gm;
const KEY_BINDINGS = /^key_(key\.[\w.]+):([^\r\n]*)/gm;
const RIGHT_SHIFT = "key.keyboard.right.shift";
const WORLD_MENU_KEY = "key.keyboard.g";
const FRACTION = /^(?:0(?:\.\d+)?|1(?:\.0+)?)$/;

function fingerprint(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

async function readProfileOptions(file) {
  if (path.basename(file).toLowerCase() !== FILENAME) {
    throw new Error("Выбери options.txt из папки профиля Minecraft 1.21.11.");
  }
  const info = await stat(file);
  if (!info.isFile() || info.size > LIMIT) throw new Error("Файл настроек недоступен или слишком велик.");
  const bytes = await readFile(file);
  const text = bytes.toString("utf8");
  if (bytes.length > LIMIT || !Buffer.from(text,"utf8").equals(bytes)) throw new Error("Формат файла настроек не поддерживается.");
  const versions = [...text.matchAll(/^\uFEFF?version:([^\r\n]*)/gm)];
  if (versions.length !== 1 || versions[0][1] !== DATA_VERSION) throw new Error("Этот файл настроек должен быть от Minecraft Java 1.21.11.");
  return {text, token:fingerprint(bytes), profile:path.basename(path.dirname(file))};
}

async function readHurtCamera(file) {
  const current = await readProfileOptions(file);
  const matches = [...current.text.matchAll(CAMERA)];
  const raw = matches[0]?.[1];
  if (matches.length !== 1 || !FRACTION.test(raw)) {
    throw new Error("В файле не удалось прочитать настройку наклона при уроне.");
  }
  return {...current, value:Math.round(Number(raw) * 100)};
}

const isPercent = (value) => Number.isInteger(value) && value >= 0 && value <= 100;
const toFraction = (value) => (value / 100).toFixed(2).replace(/0$/, "");

async function writeHurtCamera(file, token, value, mayWrite) {
  if (!isPercent(value)) throw new Error("Сила наклона должна быть от 0 до 100%.");
  const current = await readHurtCamera(file);
  const updated = current.text.replace(CAMERA, `damageTiltStrength:${toFraction(value)}`);
  const savedToken = await writeProfileOptions(file, token, current, updated, mayWrite);
  return {token:savedToken,value,profile:current.profile};
}

async function readSoundLevels(file) {
  const current = await readProfileOptions(file);
  const values = {};
  for (const [,category,raw] of current.text.matchAll(VOLUME)) {
    if (Object.hasOwn(values,category) || !FRACTION.test(raw)) {
      throw new Error("В файле не удалось прочитать громкость категории звука.");
    }
    values[category] = Math.round(Number(raw) * 100);
  }
  if (!Object.keys(values).length) throw new Error("В файле нет настроек категории звука.");
  return {...current,values};
}

async function writeSoundLevels(file, token, changes, mayWrite) {
  const current = await readSoundLevels(file);
  if (!changes || typeof changes !== "object" || Array.isArray(changes) ||
      Object.entries(changes).some(([category,level]) => !Object.hasOwn(current.values,category) || !isPercent(level))) {
    throw new Error("Укажи известные категории звука и значения от 0 до 100%.");
  }
  const updated = current.text.replace(VOLUME, (line,category) => (
    Object.hasOwn(changes,category) && changes[category] !== current.values[category] ?
      `soundCategory_${category}:${toFraction(changes[category])}` : line));
  const savedToken = await writeProfileOptions(file, token, current, updated, mayWrite);
  return {token:savedToken,values:{...current.values,...changes},profile:current.profile};
}

async function readNativeMenuKey(file) {
  const current = await readProfileOptions(file);
  const entries = [...current.text.matchAll(QUICK_ACTIONS)];
  const key = entries[0]?.[1];
  if (entries.length !== 1 || !/^(?:key\.keyboard|key\.mouse)\.[\w.]+$/.test(key)) {
    throw new Error("В файле не удалось прочитать клавишу быстрых действий Minecraft.");
  }
  const conflicts = otherGameplayBindings(current.text)
    .filter(([,name,value]) => value === RIGHT_SHIFT)
    .map(([,name]) => name);
  return {...current,binding:{key,rightShift:key === RIGHT_SHIFT,conflicts}};
}

function otherGameplayBindings(text) {
  return [...text.matchAll(KEY_BINDINGS)]
    .filter(([,name]) => name !== "key.quickActions" && !name.startsWith("key.debug."));
}

async function writeNativeMenuKey(file, token, selection, mayWrite) {
  if (selection !== "worldMenu") throw new Error("Неизвестное назначение клавиши быстрых действий.");
  const current = await readNativeMenuKey(file);
  const {rightShift} = current.binding;
  if (rightShift && otherGameplayBindings(current.text).some(([,name,value]) => value === WORLD_MENU_KEY)) {
    throw new Error("Клавиша G уже назначена другому действию. Переназначь «Быстрые действия» в управлении Minecraft.");
  }
  const updated = rightShift ? current.text.replace(QUICK_ACTIONS,`key_key.quickActions:${WORLD_MENU_KEY}`) : current.text;
  const savedToken = await writeProfileOptions(file,token,current,updated,mayWrite);
  const binding = rightShift ? {...current.binding,key:WORLD_MENU_KEY,rightShift:false} : current.binding;
  return {token:savedToken,profile:current.profile,binding};
}

async function writeProfileOptions(file, token, current, updated, mayWrite) {
  if (current.token !== token) throw new Error("Minecraft изменил настройки. Выбери файл заново перед сохранением.");
  if (!mayWrite()) throw new Error("Закрой Minecraft перед изменением файла настроек.");
  if (updated === current.text) return token;
  const temporary = path.join(path.dirname(file),`.rimvisuals-options-${randomUUID()}.tmp`);
  const handle = await open(temporary,"wx");
  try {
    try {
      await handle.writeFile(updated,"utf8");
    } finally {
      await handle.close();
    }
    if (!mayWrite()) throw new Error("Закрой Minecraft перед изменением файла настроек.");
    if ((await readProfileOptions(file)).token !== token) throw new Error("Файл настроек изменился во время сохранения.");
    await rename(temporary,file);
  } finally {
    await rm(temporary,{force:true}).catch(() => {});
  }
  return fingerprint(Buffer.from(updated,"utf8"));
}

module.exports = {readHurtCamera, writeHurtCamera, readSoundLevels, writeSoundLevels, readNativeMenuKey, writeNativeMenuKey};
