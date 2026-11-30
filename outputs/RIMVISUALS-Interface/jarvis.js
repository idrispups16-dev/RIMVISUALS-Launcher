(() => {
  "use strict";

  const limit = 50;
  const key = "rimvisuals-jarvis-local-v1";
  const aliases = {reaper:["жнец", "жнеца", "фантом", "фантома", "хранитель затмения", "хранителя затмения", "эффект убийства", "килл эффект", "килл еффект"], jump:["круги", "прыжковые круги"],
    rabbit:["модель", "модели", "кролика", "скин"], reticle:["прицел"], blood:["эффект крови"],
    mace:["булава", "булавы", "сокрушающий удар"], trails:["следы"], footprints:["отпечатки", "отпечатки шагов"],
    snowfall:["снегопад"], aurora:["сияние", "северное сияние"], zoom:["зум", "приближение"]};
  const colors = {"белый":"#ffffff", "белым":"#ffffff", "красный":"#e14d55", "красным":"#e14d55",
    "фиолетовый":"#9a6ee7", "фиолетовым":"#9a6ee7", "голубой":"#69b9e6", "голубым":"#69b9e6",
    "зелёный":"#6eba91", "зелёным":"#6eba91", "розовый":"#ec87b5", "розовым":"#ec87b5",
    "мятный":"#bce4d5", "мятным":"#bce4d5", "огненный":"#ee7947", "огненным":"#ee7947", "сиреневый":"#9a6ee7", "сиреневым":"#9a6ee7"};
  const groups = {visuals:"Визуал", interface:"Интерфейс", utility:"Утилиты", servers:"Серверы", sound:"Звук"};
  let pending = null;
  let history = [];
  let quota;
  let applying = false;

  const normalize = text => text.trim().toLocaleLowerCase("ru").replaceAll("ё", "е").replace(/\s+/g, " ");
  const localDay = () => new Date().toLocaleDateString("sv-SE");

  function dailyQuota() {
    const day = localDay();
    if (quota?.day === day) return quota;
    try {
      const saved = JSON.parse(localStorage.getItem(key));
      if (saved?.day === day && Array.isArray(saved.requests)) {
        quota = {day, requests:saved.requests.filter(item => typeof item === "string").slice(0,limit)};
        return quota;
      }
    } catch { /* the quota still works in this window */ }
    quota = {day, requests:[]};
    return quota;
  }

  function count(text) {
    const state = dailyQuota();
    const request = normalize(text);
    if (state.requests.includes(request)) return true;
    if (state.requests.length >= limit) return false;
    state.requests.push(request);
    try { localStorage.setItem(key, JSON.stringify(state)); } catch { /* retain the in-memory quota */ }
    return true;
  }

  function locate(text, modules) {
    const candidates = modules.flatMap(module => [module.name.split(" · ")[0], module.id, ...(aliases[module.id] || [])]
      .map(label => ({module, label:normalize(label)})));
    return candidates.filter(({label}) => (" " + normalize(text).replace(/[^\p{L}\p{N}#-]+/gu, " ") + " ").includes(` ${label} `))
      .sort((a,b) => b.label.length - a.label.length)[0]?.module;
  }

  function propose(text, context) {
    const {modules, findProfile, live} = context;
    const settings = context.settings();
    if (!settings) return {message:"Свяжи ClickGUI с миром кнопкой в верхней панели."};
    const request = normalize(text);
    const load = text.match(/^(?:загрузи|открой) конфиг\s+(.+)$/iu);
    if (load) {
      const profile = findProfile(load[1].replace(/^[«"]|[»"]$/g, ""));
      return profile ? {profile, title:`Загрузить конфиг «${profile.name}»`, changes:[]} : {message:"Такого конфига нет."};
    }
    if (/^(где|что делает|как найти)\s/u.test(request)) {
      const module = locate(text,modules);
      return {message:module ? `${groups[module.category]} → ${module.name}. ${module.description}` : "Поиск по названию находится во вкладке «Все»."};
    }

    const save = text.match(/(?:^|,?\s+и\s+)(?:сохрани(?: конфиг)?(?: как)?)\s+([^,]+)$/iu);
    const saveName = save?.[1]?.trim().replace(/^[«"]|[»"]$/g, "");
    if (saveName && (saveName.length > 32 || findProfile(saveName))) return {message:"Выбери новое имя конфига длиной до 32 символов."};

    const changes = [];
    const set = (id, field, label, value) => {
      if (live && !context.canChange(id,field,value)) throw new Error("Этот параметр пока недоступен в связанном мире.");
      const old = settings[id]?.[field];
      if (old !== value) changes.push({id, field, label, old, value});
    };
    const commands = normalize(save ? text.slice(0,save.index) : text).split(/,\s*|\s+и\s+(?=включи|выключи|уменьши|увеличь|поставь|смени)/u).filter(Boolean);
    for (const command of commands) {
      if (/^верни (?:мой )?скин$/u.test(command)) {
        set("rabbit","enabled","CustomModels",false);
        continue;
      }
      if (/^(?:смени|поставь|выбери)\s.*кролик/u.test(command)) {
        set("rabbit","enabled","CustomModels",true);
        set("rabbit","variant","Модель","rabbit");
        continue;
      }
      if (/^(уменьши|увеличь) (?:размер )?hud$/u.test(command)) {
        const down = command.startsWith("уменьши");
        for (const module of modules.filter(item => item.id.endsWith("-hud") && Number.isFinite(settings[item.id]?.size))) {
          const size = Math.min(1.5,Math.max(.6,settings[module.id].size + (down ? -.15 : .15)));
          if (live && !context.canChange(module.id,"size",size)) continue;
          set(module.id,"size",module.name,Number(size.toFixed(2)));
        }
        continue;
      }
      const module = locate(command, modules);
      if (!module) return {message:"Такого модуля в текущем каталоге нет. Используй название из списка «Все»."};
      if (module.camera) return {message:"Открой Hurt Camera во вкладке «Визуал». Там можно изменить настройку наклона для следующего запуска Minecraft."};
      if (module.preset) return {message:`${module.name} настраивается в карточке «Визуал». Minecraft применяет его из меню «Наборы ресурсов».`};
      if (module.ambience && !live) return {message:`${module.name} переключается в ClickGUI после связи с миром.`};
      if (module.worldMenu && !(live && window.rimGameSettings.isWorldModule(module.id))) return {message:module.description};
      if (module.audio) return {message:"Громкость Minecraft меняется в Sound Controller во вкладке «Звук»."};
      if (/^(включи|выключи)\s/u.test(command)) {
        set(module.id,"enabled",module.name,command.startsWith("включи"));
        continue;
      }
      if (/^(выбери|поставь|смени)\s/u.test(command) && module.variants) {
        const variant = module.variants.find(([id,label]) => command.includes(normalize(label)) || command.includes(id) ||
          (id === "eclipse-warden" && command.includes("хранителя затмения")));
        if (variant) {
          set(module.id,"enabled",module.name,true);
          set(module.id,"variant",`Вариант · ${module.name}`,variant[0]);
          continue;
        }
      }
      const color = command.match(/#[\da-f]{6}(?:\s|$)/u)?.[0]?.trim() ?? Object.entries(colors).find(([name]) => command.includes(normalize(name)))?.[1];
      if (/^(сделай|поставь|цвет)\s/u.test(command) && module.color && color) {
        set(module.id,"color",`Цвет · ${module.name}`,color);
        continue;
      }
      return {message:"Можно включить модуль, выключить его, выбрать вариант, задать цвет или загрузить конфиг."};
    }
    if (!changes.length && !saveName) return {message:"Эта настройка уже применяется."};
    return {title:"Изменить настройки", changes, saveName};
  }

  const make = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    return node;
  };

  function render(panel, context) {
    const form = make("form","jarvis-form");
    const input = make("input");
    input.required = true;
    input.maxLength = 250;
    input.placeholder = "Например, выключи JumpCircles";
    input.setAttribute("aria-label","Запрос к RIM Jarvis");
    const send = make("button","primary","Отправить");
    send.type = "submit";
    form.append(input, send);
    const badge = make("p","jarvis-note");
    const list = make("ol","jarvis-history");
    list.setAttribute("aria-live","polite");
    const card = make("section","jarvis-card");
    const describe = value => typeof value === "boolean" ? (value ? "включено" : "выключено") : String(value);

    function say(role, text) {
      history = [...history, {role,text}].slice(-20);
      draw();
    }

    function draw() {
      badge.textContent = `${context.live ? "Команды Minecraft" : "Локальные команды Loader"} · осталось ${limit - dailyQuota().requests.length} из ${limit} на сегодня`;
      list.replaceChildren(...history.map(({role,text}) => make("li","",`${role} · ${text}`)));
      card.replaceChildren();
      card.hidden = !pending;
      if (!pending) return;
      const proposal = pending;
      card.append(make("strong","",proposal.title));
      for (const change of proposal.changes) card.append(make("p","",`${change.label} · ${describe(change.old)} → ${describe(change.value)}`));
      if (proposal.saveName) card.append(make("p","",`Сохранить конфиг «${proposal.saveName}»`));
      const actions = make("div","jarvis-actions");
      const accept = make("button","primary","Принять");
      const reject = make("button","secondary","Отклонить");
      accept.type = reject.type = "button";
      accept.addEventListener("click", () => {
        pending = null;
        try {
          const applied = context.apply(proposal);
          if (applied?.then) {
            applying = true;
            say("Jarvis","Жду подтверждения Minecraft…");
            Promise.resolve(applied).then(
              message => { applying = false; say("Jarvis",message); },
              error => { applying = false; say("Jarvis",error.message); },
            );
          } else say("Jarvis",applied);
        }
        catch (error) { say("Jarvis",error.message); }
      });
      reject.addEventListener("click", () => { pending = null; say("Jarvis","Действие отклонено."); });
      actions.append(accept,reject);
      card.append(actions);
    }

    form.addEventListener("submit", event => {
      event.preventDefault();
      const text = input.value.trim();
      if (!text) return;
      if (applying) { say("Jarvis","Дождись ответа мира."); return; }
      if (pending) { say("Jarvis","Прими или отклони предыдущую карточку."); return; }
      if (!count(text)) { say("Jarvis","Дневной лимит исчерпан. Повторить уже введённый запрос можно без расхода лимита."); return; }
      let next;
      try { next = propose(text, context); }
      catch (error) { next = {message:error.message}; }
      pending = next.message ? null : next;
      say("Ты",text);
      if (next.message) say("Jarvis",next.message);
      input.value = "";
    });
    panel.replaceChildren(badge, list, card, form);
    draw();
  }

  window.rimJarvis = Object.freeze({render});
})();
