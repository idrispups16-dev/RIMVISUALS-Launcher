(() => {
  "use strict";

  const profilesKey = "rimvisuals-profiles-v1";
  const themeKey = "rimvisuals-theme-v1";
  const themes = [
    {id: "coal", name: "Уголь", colors: ["#101214", "#1b1e20", "#a6b8b0"], description: "Почти чёрный фон, светлый текст"},
    {id: "slate", name: "Сланец", colors: ["#171b20", "#242c34", "#a9c3d5"], description: "Серый фон с прохладным акцентом"},
    {id: "ashen", name: "Графит", colors: ["#171617", "#282424", "#d5b59e"], description: "Тёмные тёплые оттенки"},
  ];

  function readProfiles() {
    try {
      const saved = JSON.parse(localStorage.getItem(profilesKey));
      return Array.isArray(saved) ? saved.filter(profile => typeof profile?.name === "string" && profile.modules && typeof profile.modules === "object") : [];
    } catch {
      return [];
    }
  }

  function readTheme() {
    try {
      const saved = localStorage.getItem(themeKey);
      return themes.find(theme => theme.id === saved)?.id ?? themes[0].id;
    } catch {
      return themes[0].id;
    }
  }

  function findProfile(name) {
    const key = name.trim().toLocaleLowerCase("ru");
    return readProfiles().find(profile => profile.name.toLocaleLowerCase("ru") === key);
  }

  function saveProfile(name, modules, game, worldToggles, worldTuning) {
    const cleanName = name.trim();
    if (!cleanName || cleanName.length > 32) throw new Error("Имя конфига должно содержать от 1 до 32 символов.");
    if (findProfile(cleanName)) throw new Error("Это имя уже занято. Введи другое.");
    localStorage.setItem(profilesKey, JSON.stringify([...readProfiles(), {name: cleanName, modules, game, worldToggles, worldTuning}]));
    return cleanName;
  }

  function applyTheme(id) {
    const theme = themes.find(candidate => candidate.id === id) ?? themes[0];
    document.documentElement.dataset.theme = theme.id;
    return theme;
  }

  function selectTheme(id) {
    const selected = applyTheme(id);
    try { localStorage.setItem(themeKey, selected.id); } catch { /* temporary theme still applies */ }
    return selected;
  }

  function asButton(label, style) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = style;
    button.textContent = label;
    return button;
  }

  function renderThemes(panel) {
    const active = readTheme();
    const grid = document.createElement("div");
    grid.className = "theme-grid";
    for (const theme of themes) {
      const tile = asButton("", "theme-tile");
      tile.setAttribute("aria-pressed", String(active === theme.id));
      const swatch = document.createElement("span");
      swatch.className = "theme-swatches";
      for (const color of theme.colors) {
        const colorChip = document.createElement("span");
        colorChip.style.backgroundColor = color;
        swatch.append(colorChip);
      }
      const name = document.createElement("strong");
      name.textContent = theme.name;
      const description = document.createElement("span");
      description.textContent = theme.description;
      tile.append(swatch, name, description);
      tile.addEventListener("click", () => {
        selectTheme(theme.id);
        renderThemes(panel);
        panel.querySelector('[aria-pressed="true"]')?.focus({preventScroll:true});
      });
      grid.append(tile);
    }
    panel.replaceChildren(grid);
  }

  function renderProfiles(panel, actions) {
    const form = document.createElement("form");
    form.className = "profile-form";
    const input = document.createElement("input");
    input.required = true;
    input.maxLength = 32;
    input.placeholder = "Имя конфига";
    input.setAttribute("aria-label", "Имя конфига");
    const save = asButton("Сохранить", "primary");
    save.type = "submit";
    form.append(input, save);
    const feedback = document.createElement("p");
    feedback.className = "profile-feedback";
    feedback.setAttribute("role", "status");
    const list = document.createElement("ul");
    list.className = "profile-list";
    let working = false;

    async function run(action) {
      if (working) return;
      working = true;
      const controls = [input, save, ...list.querySelectorAll("button")];
      for (const control of controls) control.disabled = true;
      feedback.textContent = "Применяю…";
      try {
        feedback.textContent = await action();
      } catch (error) {
        feedback.textContent = error instanceof DOMException ? "Хранилище конфигов недоступно." : error.message;
      } finally {
        working = false;
        for (const control of controls) control.disabled = false;
      }
    }

    function refresh() {
      const profiles = readProfiles();
      list.replaceChildren();
      if (!profiles.length) {
        const empty = document.createElement("li");
        empty.className = "empty";
        empty.textContent = "Сохранённых конфигов пока нет";
        list.append(empty);
      }
      for (const profile of profiles) {
        const row = document.createElement("li");
        const label = document.createElement("strong");
        label.textContent = profile.name;
        const load = asButton("Загрузить", "secondary");
        load.setAttribute("aria-label", `Загрузить ${profile.name}`);
        load.addEventListener("click", () => run(() => actions.load(profile)));
        row.append(label, load);
        list.append(row);
      }
    }

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const name = input.value.trim();
      if (!name) return;
      run(async () => {
        const result = await actions.save(name);
        input.value = "";
        refresh();
        return result;
      });
    });

    panel.replaceChildren(form, feedback, list);
    refresh();
  }

  window.rimPreferences = Object.freeze({themeKey, readTheme, applyTheme, renderThemes, renderProfiles, findProfile, saveProfile});
})();
