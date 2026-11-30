(() => {
  "use strict";

  const color = (key, label, value) => ({key,label,value,type:"color"});
  const check = (key, label, value) => ({key,label,value,type:"checkbox"});
  const range = (key, label, value, min, max, step = 1, suffix = "") => ({key,label,value,min,max,step,suffix,type:"range"});
  const sky = [color("skyColor","Цвет неба","#9e8af2"), range("skyStrength","Насыщенность оттенка",60,0,100,1,"%")];
  const fog = [color("fogColor","Цвет тумана","#8ca1cf"), range("fogStart","Начало, блоки",64,8,192),
    range("fogEnd","Конец, блоки",128,16,256)];
  const fields = {
    "hit-color":[color("color","Цвет вспышки","#b56ef2")],
    sky, fog, atmosphere:[...sky,...fog],
    weather:[color("rainColor","Дождь","#5eceb5"),color("snowColor","Снег","#ace8ff")],
    water:[color("color","Цвет воды","#71d78f")],
    "water-fog":[color("color","Подводный туман","#287e8b"),range("opacity","Сила оттенка",70,0,100,1,"%")],
    "hand-lighting":[check("main","Основная рука",true),check("off","Вторая рука",true),range("level","Уровень света",15,0,15)],
    "hand-finish":[check("tint","Окраска предмета",true),color("tintColor","Цвет окраски","#bf8cff"),
      range("tintStrength","Сила окраски",40,0,100,1,"%"),check("glow","Светящийся контур",true),
      color("glowColor","Цвет контура","#ab78ff"),range("glowWidth","Ширина контура",1,1,2),
      check("main","Свет основной руки",false),check("off","Свет второй руки",false),range("level","Уровень света",15,0,15)],
    lava:[color("color","Цвет лавы","#f3958c")],
    biomes:[color("grassColor","Трава","#75ab78"),color("foliageColor","Листва","#63966c"),color("dryColor","Сухая листва","#a79868")],
    viewmodel:[...[["right","Прав."],["left","Лев."]].flatMap(([hand,label]) => [..."XYZ"].map(axis =>
      range(hand + axis,`${label} рука · ${axis}`,0,-6,6,.25))), range("scale","Общий размер",100,50,160,1,"%"),
      range("rightScale","Размер справа",100,50,160,1,"%"),range("leftScale","Размер слева",100,50,160,1,"%")],
    "flat-drops":[range("angle","Наклон",70,0,90,1,"°")],
    fullbright:[], "night-vision":[],
  };

  function normalize(preset, saved) {
    const values = {};
    for (const field of fields[preset]) {
      const value = saved?.[field.key];
      if (field.type === "color" && typeof value === "string" && /^#[a-f\d]{6}$/i.test(value)) values[field.key] = value.toLowerCase();
      if (field.type === "range" && Number.isFinite(value) && value >= field.min && value <= field.max) values[field.key] = value;
      if (field.type === "checkbox" && typeof value === "boolean") values[field.key] = value;
    }
    return values;
  }

  function render(content, preset, values, save, exportPreset, preview) {
    const datapack = preset === "water-fog";
    const panel = document.createElement("fieldset");
    panel.className = "preset-controls";
    panel.dataset.preset = preset;
    const legend = document.createElement("legend");
    legend.textContent = datapack ? "Подводный туман · датапак" : "Ресурс-пак для 1.21.11";
    panel.append(legend);
    const status = document.createElement("p");
    status.className = "preset-status";
    status.setAttribute("role", "status");
    const format = datapack ? "Сохрани ZIP в папку datapacks нужного мира и открой мир заново." : "Сохрани ZIP в папку resourcepacks и включи его в Minecraft.";
    const message = exportPreset ? format : "Экспорт доступен в приложении RIMVISUALS.";
    status.textContent = message;
    const inputs = [];
    for (const field of fields[preset]) {
      const row = document.createElement("div");
      row.className = "detail-row";
      const label = document.createElement("label");
      const input = document.createElement("input");
      input.id = `preset-${content.dataset.presetScope || preset}-${field.key}`;
      label.htmlFor = input.id;
      label.textContent = field.label;
      input.type = field.type;
      if (field.type === "range") {
        input.min = field.min;
        input.max = field.max;
        input.step = field.step;
      }
      if (field.type === "checkbox") input.checked = values[field.key] ?? field.value;
      else input.value = values[field.key] ?? field.value;
      row.append(label,input);
      if (field.type === "range") {
        const current = document.createElement("output");
        current.setAttribute("for",input.id);
        current.textContent = `${input.value}${field.suffix}`;
        input.addEventListener("input", () => { current.textContent = `${input.value}${field.suffix}`; });
        row.append(current);
      }
      input.addEventListener("input", () => {
        values[field.key] = field.type === "checkbox" ? input.checked : field.type === "range" ? Number(input.value) : input.value;
        status.textContent = message;
        save();
      });
      inputs.push({field,input});
      panel.append(row);
    }
    const actions = document.createElement("div");
    actions.className = "preset-actions";
    const write = document.createElement("button");
    write.type = "button";
    write.className = "secondary";
    write.textContent = datapack ? "Сохранить датапак" : "Сохранить ZIP";
    write.disabled = !exportPreset;
    write.addEventListener("click", async () => {
      const start = Number(inputs.find(({field}) => field.key === "fogStart")?.input.value);
      const end = Number(inputs.find(({field}) => field.key === "fogEnd")?.input.value);
      if (start + 8 > end) {
        status.textContent = "Между началом и концом тумана должно быть не меньше 8 блоков.";
        return;
      }
      write.disabled = true;
      status.textContent = "Собираю ZIP…";
      try {
        const result = await exportPreset({preset, options:normalize(preset, values)});
        if (result?.cancelled) status.textContent = "Сохранение отменено.";
        else if (result?.ok) status.textContent = datapack ? "Датапак сохранён. Чтобы применить его, открой выбранный мир заново." : "ZIP сохранён. Включи его в меню «Наборы ресурсов» Minecraft.";
        else status.textContent = result?.error || "Не удалось сохранить ZIP.";
      } catch {
        status.textContent = "Не удалось сохранить ZIP.";
      } finally {
        write.disabled = false;
      }
    });
    actions.append(write);
    if (preview) {
      const demo = document.createElement("button");
      demo.type = "button";
      demo.className = "secondary preview-button";
      demo.textContent = "Предпросмотр";
      demo.addEventListener("click",preview);
      actions.append(demo);
    }
    panel.append(actions,status);
    content.append(panel);
  }

  window.rimResourcePresets = Object.freeze({normalize,render});
})();
