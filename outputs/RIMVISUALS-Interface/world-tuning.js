(() => {
  "use strict";

  const node = typeof module === "object" && module.exports;
  const schema = node ? require("./world-tuning-schema.js") : window.rimWorldTuningSchema;
  const byKey = new Map(schema.map(spec => [spec.key,spec]));

  function digits(spec, code) {
    if (!Number.isInteger(code)) return null;
    const raw = String(code);
    if (raw[0] !== "1" || raw.length !== spec.fields.length + 1) return null;
    const values = [...raw.slice(1)].map(Number);
    return values.every((value,index) => value >= 1 && value <= spec.fields[index][2].length) ? values : null;
  }

  function command(key, code) {
    const spec = byKey.get(key);
    const values = spec && digits(spec,code);
    if (!values) throw new Error("Неизвестные настройки визуала.");
    const offset = values.reduce((index,value,position) => index * spec.fields[position][2].length + value - 1,0);
    return spec.start + offset;
  }

  function change(payload) {
    if (!Number.isInteger(payload)) return null;
    const spec = schema.find(item => payload >= item.start && payload < item.start + item.size);
    if (!spec) return null;
    let offset = payload - spec.start;
    const values = spec.fields.map(() => 0);
    for (let index = values.length - 1; index >= 0; index--) {
      const radix = spec.fields[index][2].length;
      values[index] = offset % radix + 1;
      offset = Math.floor(offset / radix);
    }
    return {type:"tuning", key:spec.key, code:Number(`1${values.join("")}`)};
  }

  function readSnapshot(line) {
    const match = /\[CHAT\]\s+RIMVISUALS FX 1 TUNE((?: [1-9]\d{2,5}){1,20})\s*$/.exec(line);
    if (!match) return null;
    const values = match[1].trim().split(" ").map(Number);
    if (values.length !== schema.length || !schema.every((spec,index) => digits(spec,values[index]))) return null;
    return {type:"tuning", values:Object.fromEntries(schema.map(({key},index) => [key,values[index]]))};
  }

  const api = Object.freeze({schema,command,change,readSnapshot,spec:key => byKey.get(key)});
  if (node) module.exports = api;
  else window.rimWorldTuning = api;
})();
