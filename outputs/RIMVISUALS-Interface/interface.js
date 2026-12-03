(() => {
  "use strict";

  const el = (id) => document.getElementById(id);
  const canvas = el("effects");
  const effects = window.createRIMVISUALSEffects(canvas);
  const host = window.rimvisualsHost;
  const desktopPreview = host?.overlayPreview === true;
  const preferences = window.rimPreferences;
  const jarvis = window.rimJarvis;
  const gameSettings = window.rimGameSettings;
  const worldTuning = window.rimWorldTuning;
  const resourcePresets = window.rimResourcePresets;
  const hud = window.rimHud;
  const playerHud = window.createRIMVISUALSPlayerHud(el("hud"));
  const serverHud = window.createRIMVISUALSServerHud(el("hud"));
  const inventoryHud = window.createRIMVISUALSInventoryHud(el("hud"));
  const targetHud = window.createRIMVISUALSTargetHud(el("hud"));
  const versions = ["1.21.11", "1.21.4"];
  const servers = [["holyworld","HolyWorld"],["funtime","FunTime"]];
  const serverFields = [["aliases","Дополнительные адреса"],["eventPrefix","Префикс событий"],
    ["timerPrefix","Префикс таймеров"],["regionPrefix","Префикс регионов"]];
  const tuneModules = {"sword-trails":"sword",hit:"hit","pearl-trails":"pearl","projectile-trails":"proj",hat:"hat",
    reaper:"kill",totem:"totem",target:"focus","critical-particles":"crit",block:"block","visual-hitbox":"hitbox",
    footprints:"steps",snowfall:"winter",aurora:"winter","anchor-fade":"anchor"};
  const modules = [
    {id: "reaper", name: "Kill Effect", category: "visuals", description: "Сцена гибели с фигурой и собственной анимацией.", color: "#de4940", variants: [["reaper","Жнец"],["sentinel","Фантом"],["eclipse-warden","Хранитель затмения"],["shahed","Шахед"],["ovulation","Овуляция"],["prison","Заточение"]]},
    {id: "jump", name: "JumpCircles", category: "visuals", description: "Кольца расходятся от места прыжка и постепенно гаснут.", color: "#bce4d5"},
    {id: "hit", name: "Hit Effect", category: "visuals", description: "Вспышка частиц в точке попадания.", color: "#f1bf79"},
    {id: "pearl-trails", name: "Pearl Trails", category: "visuals", worldMenu:true, description: "След летящего жемчуга."},
    {id: "projectile-trails", name: "Projectile Trails", category: "visuals", worldMenu:true, description: "След летящих снарядов."},
    {id: "critical-particles", name: "Critical Particles", category: "visuals", worldMenu:true, description: "Дополнительные искры при вероятном критическом ударе."},
    {id: "sharpness-particles", name: "Sharpness Particles", category: "visuals", worldMenu:true, description: "Вспышка при прямом попадании. Количество частиц зависит от уровня Остроты."},
    {id: "damage-particles", name: "Damage Particles", category: "visuals", worldMenu:true, description: "Частицы у ближайшей сущности после урона."},
    {id: "hit-marker", name: "Hit Marker", category: "visuals", description: "Метка вокруг прицела после подтверждённого попадания. Требуется связь с миром.", color: "#f0ddad"},
    {id: "damage-tint", name: "Damage Tint", category: "visuals", description: "Края экрана на мгновение окрашиваются при потере здоровья. Требуется связь с миром.", color: "#dd6e62"},
    {id: "hurt-camera", name: "Hurt Camera", category: "visuals", camera:true, description: "Сила наклона камеры при уроне в Minecraft 1.21.11."},
    {id: "sword-trails", name: "Sword Trails", category: "visuals", worldMenu:true, description: "Дуга после подтверждённого удара мечом. Цвет, ширина, дальность, интервал и интенсивность доступны в G → Настройки визуалов."},
    {id: "explosion-effects", name: "Explosion Effects", category: "visuals", worldMenu:true, description: "Расширяющаяся волна у TNT и вагонетки с TNT при срабатывании фитиля."},
    {id: "crystal-scale", name: "Crystal Scale", category: "visuals", worldMenu:true, description: "Растущий контур и вращающиеся осколки вокруг обнаруженного кристалла Края."},
    {id: "crystal-fade", name: "Crystal Fade", category: "visuals", worldMenu:true, description: "Затухающий ореол и поднимающиеся стеклянные осколки вокруг кристалла Края."},
    {id: "anchor-fade", name: "Anchor Fade / Scale", category: "visuals", worldMenu:true, description: "Частицы при зарядке и затухающая копия у использованного якоря возрождения."},
    {id: "blood", name: "BloodHit", category: "visuals", description: "Красные частицы расходятся от удара и падают по дуге.", color: "#b92f3a"},
    {id: "hit-color", name: "Hit Color", category: "visuals", description: "Настраивает цвет вспышки урона на сущностях.", preset:"hit-color", preview:true, color: "#b56ef2"},
    {id: "mace", name: "MaceSmash", category: "visuals", description: "Ударная волна по земле и короткая вспышка.", color: "#f08c6e"},
    {id: "trails", name: "Trails", category: "visuals", description: "Светящийся след с плавным затуханием от конца к началу.", color: "#a8cce9"},
    {id: "footprints", name: "Footprints · Отпечатки", category: "visuals", ambience: true, description: "Левые и правые следы на снегу и мягких блоках. Поверхность и время показа настраиваются в меню G."},
    {id: "snowfall", name: "Snowfall · Снегопад", category: "visuals", ambience: true, description: "Снежинки под открытым небом. Плотность настраивается в меню G."},
    {id: "aurora", name: "Aurora · Северное сияние", category: "visuals", ambience: true, description: "Движущиеся полосы над горизонтом. Палитра и размер частиц настраиваются в меню G."},
    {id: "particles", name: "Particles", category: "visuals", description: "Плавающие частицы поверх игры с настройкой цвета, размера и скорости.", color: "#a9c9ce", ambient: true},
    {id: "pulse-glow", name: "Pulse Glow", category: "visuals", description: "Мягкая пульсация по краям игрового окна.", color: "#a9a4d0", ui: true},
    {id: "golden-apple-glow", name: "Golden Apple Glow", category: "visuals", description: "Золотое свечение по краям игрового окна, пока у игрока есть сердца поглощения. Требуется связь с миром.", color: "#efba6b", ui: true},
    {id: "prediction", name: "Prediction", category: "visuals", description: "Предпросмотр траектории с отметкой точки приземления.", color: "#9cd8c4"},
    {id: "block", name: "Block Overlay", category: "visuals", worldMenu:true, preview:true, description: "Настраиваемый контур формы выбранного блока.", color: "#b8d9d3"},
    {id: "hit-box", name: "HitBox Customizer", category: "visuals", description: "Контур вокруг демонстрационной цели.", color: "#e5d0aa"},
    {id: "visual-hitbox", name: "Visual Hitbox", category: "visuals", worldMenu:true, description: "Контур с учётом масштаба цели. Цвет, толщина и тип целей настраиваются в G → Настройки визуалов."},
    {id: "entity-outline", name: "Entity Outline", category: "visuals", worldMenu:true, description: "Силуэт моба под прицелом в связанном одиночном мире. Цвет выбирается в G → Настройки визуалов."},
    {id: "target", name: "Target Highlight", category: "visuals", worldMenu:true, preview:true, description: "Кольцо у ног цели под прицелом.", color: "#79d0c0"},
    {id: "target-last", name: "Target Highlight · Последний удар", category: "visuals", worldMenu:true, description: "Отдельное кольцо у цели последнего попадания."},
    {id: "item-highlighter", name: "Item Highlighter", category: "visuals", worldMenu:true, description: "Метки над лежащими предметами."},
    {id: "hands", name: "CustomHands", category: "visuals", description: "Пример окраски руки от первого лица.", color: "#456567"},
    {id: "hand-color", name: "Hand Color", category: "visuals", description: "Регулируемая окраска поддерживаемых предметов в руках от первого лица.", preset:"hand-finish"},
    {id: "hand-glow", name: "Hand Glow", category: "visuals", description: "Настраиваемый светящийся контур поддерживаемых предметов в руках от первого лица.", preset:"hand-finish"},
    {id: "swing", name: "Swing Animations", category: "visuals", worldMenu:true, manual:true, preview:true, description: "В Minecraft открой G → Взмах оружия. Стиль сохраняется на выбранном мече, топоре или булаве в основной руке и сбрасывается там же.", color: "#537178"},
    {id: "offhand", name: "LeftHandItem", category: "visuals", description: "Предпросмотр взмаха с предметом в левой руке.", color: "#869595"},
    {id: "rabbit", name: "CustomModels · Rabbit", category: "visuals", description: "Предпросмотр модели с отдельной анимацией движения.", color: "#eee8db", variants: [["rabbit","Кролик"],["timber","Деревянный странник"],["teal","Бирюзовые хвосты"],["wanderer","Аниме-персонаж"]]},
    {id: "hat", name: "China Hat", category: "visuals", description: "Предпросмотр головного убора, закреплённого над моделью.", color: "#a67c55"},
    {id: "armor", name: "ArmorColorful", category: "visuals", description: "Цвет брони с пульсацией яркости.", color: "#538e85"},
    {id: "totem", name: "Totem Fade / Scale", category: "visuals", description: "Дополнительная анимация тотема сбоку. Затухание и уменьшение настраиваются в G → Настройки визуалов.", color: "#92bc73"},
    {id: "totem-world", name: "Totem Effect · В мире", category: "visuals", worldMenu:true, description: "Дополнительная анимация при срабатывании тотема."},
    {id: "totem-fade", name: "Totem Fade", category: "visuals", worldMenu:true, description: "Затухание копии тотема. Параметры доступны в карточке Totem Fade / Scale."},
    {id: "totem-scale", name: "Totem Scale", category: "visuals", worldMenu:true, description: "Масштабирование копии тотема. Параметры доступны в карточке Totem Fade / Scale."},
    {id: "tnt-label", name: "TNT Indicator", category: "visuals", worldMenu:true, description: "Отсчёт над подожжённым TNT и вагонеткой с TNT."},
    {id: "anchor", name: "Anchor Fade / Scale", category: "visuals", description: "Якорь проявляется, увеличивается и затухает.", color: "#aa8dad"},
    {id: "crystal", name: "Crystal Fade / Scale", category: "visuals", description: "Подъём, масштабирование и затухание кристалла.", color: "#a5ccd1"},
    {id: "fog", name: "Custom Fog", category: "visuals", description: "Цвет и дальность дистанционного тумана. Туман воды и лавы сохраняется.", preset:"fog", preview:true, color:"#8ca1cf"},
    ...[
      ["sky","Custom Sky","Цвет и насыщенность небосвода Верхнего мира."],
      ["atmosphere","Atmosphere","Небо и дистанционный туман в одном ресурс-паке."],
      ["weather","Weather Color","Отдельные цвета дождя и снега."],
      ["water","Water Color","Оттенок анимированных текстур воды с учётом цвета биома."],
      ["lava","Lava Color","Оттенок анимированных текстур лавы."],
      ["biomes","Biome Colors","Цвет травы, обычной и сухой листвы в климатических палитрах."],
      ["viewmodel","Viewmodel Editor","Положение и размер поддерживаемых предметов в первом лице."],
      ["hand-lighting","Hand Lighting","Минимальный уровень света для поддерживаемых мечей и инструментов в основной и второй руке от первого лица."],
      ["flat-drops","Item Physics · Наклон","Наклон ряда выпавших предметов. Предметы продолжают вращаться и покачиваться."],
      ["fullbright","Fullbright","Яркая карта освещения для Minecraft."],
      ["night-vision","Night Vision Fade","Стабильное освещение, пока действует ночное зрение."],
    ].map(([id,name,description]) => ({id,name,description,category:"visuals",preset:id})),
    {id: "apple", name: "AppleIndicator", category: "interface", worldMenu:true, preview:true, description: "Золотой импульс в мире после золотого яблока.", color: "#e1a74c"},
    {id: "reticle", name: "Crosshair", category: "interface", description: "Дополнительный прицел в центре экрана.", color: "#e7eee9", ui: true},
    {id: "watermark", name: "Watermark", category: "interface", description: "Компактный логотип поверх игры.", ui: true},
    {id: "info-hud", name: "Info HUD", category: "interface", description: "Локальное время и FPS, полученный от Minecraft 1.21.11.", ui: true},
    {id: "target-hud", name: "Target HUD", category: "interface", description: "Здоровье и расстояние до цели под прицелом.", ui:true, worldMenu:true},
    {id: "totem-bar", name: "Totem Bar", category: "interface", worldMenu:true, description: "Количество тотемов в инвентаре, хотбаре и второй руке."},
    {id: "saturation-hud", name: "Saturation HUD", category: "interface", worldMenu:true, description: "Голод и насыщение над хотбаром."},
    {id: "low-hp", name: "Low HP", category: "interface", worldMenu:true, description: "Предупреждение о низком здоровье. Порог выбирается в G → HUD."},
    {id: "compass", name: "Compass HUD", category: "interface", worldMenu:true, description: "Направление взгляда над хотбаром."},
    {id: "tnt-timer", name: "TNT Timer", category: "interface", worldMenu:true, description: "Дистанция и время до взрыва ближайшего подожжённого TNT или вагонетки с TNT."},
    {id: "xyz-hud", name: "Координаты XYZ", category: "interface", worldMenu:true, description: "Координаты игрока в строке над хотбаром."},
    {id: "potion-hud", name: "Potion HUD", category: "interface", description: "Эффекты и таймеры в игре. Включается в G → HUD.", ui: true, worldMenu:true},
    {id: "armor-hud", name: "Armor HUD", category: "interface", description: "Прочность надетой брони. Включается в G → HUD.", ui: true, worldMenu:true},
    {id: "inventory-hud", name: "Inventory HUD", category: "interface", description: "Сетка с названиями и количеством предметов из своего инвентаря в связанном одиночном мире.", worldMenu:true},
    {id: "speed-hud", name: "Speed HUD", category: "interface", description: "Скорость движения в блоках в секунду. Включается в G → HUD.", worldMenu:true},
    {id: "cooldowns", name: "Cooldowns", category: "interface", description: "Отсчёт по штатной длительности для жемчуга, плода хоруса, заряда ветра и козьего рога. Включается в G → HUD.", worldMenu:true},
    {id: "notifications", name: "Notifications", category: "interface", description: "Предупреждения о низком здоровье, износе брони и срабатывании тотема. Включается в G → HUD.", worldMenu:true},
    {id: "local-markers", name: "Local Markers", category: "utility", description: "Три личные метки и расстояние до них. Сохраняются через G → Утилиты, отображаются через G → HUD.", worldMenu:true},
    {id: "shulker-preview", name: "Shulker Preview", category: "utility", description: "Показывает ячейки шалкера из любой руки с подсказками предметов. Открывается в G → Утилиты.", worldMenu:true},
    {id: "local-friends", name: "Друзья в мире", category: "utility", description: "До 12 подтверждённых друзей в мире. В G → Утилиты можно выбрать друга, отправить ему позицию или удалить связь.", worldMenu:true},
    {id: "cps-hud", name: "CPS", category: "interface", description: "Клики левой и правой кнопками за последнюю секунду в активном окне игры.", ui:true},
    {id: "keystrokes-hud", name: "Keystrokes", category: "interface", description: "Подсвечивает WASD, пробел, Shift и кнопки мыши во время игры.", ui:true},
    {id: "session-hud", name: "Session Info", category: "interface", description: "Показывает время с подключения к выбранной игровой сессии.", ui:true},
    {id: "hotkeys-hud", name: "Assigned Keys HUD", category: "interface", description: "Напоминает клавиши ClickGUI и меню мира.", ui:true},
    {id: "performance-hud", name: "Performance Monitor", category: "interface", description: "Показывает текущий, средний и минимальный FPS, загрузку процессора и память окна Minecraft.", ui:true},
    {id: "performance", name: "Performance", category: "utility", description: "Ограничивает число эффектов и разрешение отрисовки оверлея. При низком FPS режим может уменьшать нагрузку автоматически.", ui:true, variants:[["balanced","Обычный"],["light","Лёгкий"],["full","Детальный"]]},
    {id: "aspect-ratio", name: "Aspect Ratio", category: "visuals", description: "Добавляет полосы выбранных пропорций поверх окна.", ui:true, variants:[["21:9","21:9"],["16:9","16:9"],["4:3","4:3"]]},
    {id: "sound-controller", name: "Sound Controller", category: "sound", description: "Общая громкость окна во время игры. Громкость отдельных категорий сохраняется в профиле Minecraft из Loader.", ui:true, audio:true},
    {id: "zoom", name: "Zoom", category: "utility", description: "Приближает изображение выбранного игрового окна, пока удерживаешь назначенную клавишу.", ui:true},
    ...servers.flatMap(([id,name]) => [
      {id:`${id}-helper`, name:`${name} Helper`, category:"servers", ui:true, server:id,
        description:"Читает подходящие системные сообщения из журнала выбранного профиля. Префиксы должны совпадать с текстом сервера."},
      ...[["hud","Helper HUD","Адрес, последнее событие и регион"],["events","Events","Последнее событие"],
        ["cooldowns","Cooldowns","Таймеры из системных сообщений"],["regions","Regions","Последний полученный регион"],
        ["notices","Notifications","Короткие уведомления о новых сообщениях"]].map(([key,title,description]) =>
        ({id:`${id}-${key}`,name:`${name} ${title}`,category:"servers",ui:true,description:`${description} при активном ${name} Helper.`})),
    ]),
  ];
  const moduleById = new Map(modules.map((item) => [item.id, item]));
  const categoryNames = new Map([...document.querySelectorAll("[data-category]")].map((button) => [button.dataset.category, button.textContent]));
  const storeKey = "rimvisuals-interface-settings-v1";
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  const shell = {view: "home", category: "visuals", expanded: "reaper", selected: "reaper", open: false, progress: 0, session: null, connecting: false, overlay: false};
  const settings = {};
  const knownSessions = new Map();
  let frame = 0;
  let previousFrame = 0;
  let columnCount = 0;
  let gameValues = null;
  let ambienceValues = null;
  let moduleValues = null;
  let tuningValues = null;
  const tuningDrafts = new Map();
  let inventorySnapshot = null;
  let renderedInventory = null;
  let gamePending = false;
  let fpsWanted = false;
  let measuredFps = null;
  let audioState = null;
  let audioPending = false;
  let audioStatus = "";
  let cameraProfile = null;
  let soundProfile = null;
  let soundDraft = {};
  let soundOptionsBusy = false;
  let soundOptionsMessage = "";
  let performanceWanted = false;
  let cameraBusy = false;
  let cameraStatus = "";
  let sentServerRules = "";
  let sentZoom = "";
  let zoomStatus = "";

  let sessionScope = null;
  const eventVisuals = new Set(["hit-marker","damage-tint","golden-apple-glow","totem"]);
  const hasGameBridge = () => Boolean(shell.overlay && sessionScope?.world && host?.gameSettings);

  function usesWorld(module) {
    return Boolean(module.worldMenu || module.ambience || eventVisuals.has(module.id) ||
      gameSettings.isWorldModule(module.id) || gameSettings.accepts(module.id,"enabled",true));
  }

  function overlayModule(module) {
    return !usesWorld(module) && (module.ui || module.ambient || module.audio);
  }

  function worldNotice() {
    if (!sessionScope) return "Ожидаю окно Minecraft";
    if (sessionScope.version !== "1.21.11") return sessionScope.version + " · Только оверлей: пакет эффектов собран для 1.21.11";
    if (!sessionScope.world) return "Игровые эффекты доступны в одиночном мире";
    return gameValues ? "Мир подключён" : "Подключи мир с датапаком RIMVISUALS";
  }

  function showSessionScope() {
    el("sync-game").hidden = !hasGameBridge();
    el("game-status").hidden = !shell.overlay;
    if (shell.overlay) showGameStatus(worldNotice());
  }
  const inToolsPanel = () => ["profiles","themes","assistant"].includes(shell.category);

  function liveFields(id) {
    return hasGameBridge() ? gameValues?.[id] ?? gameSettings.decode(9536)[id] : undefined;
  }

  function showGameStatus(message) {
    el("game-status").textContent = message;
    el("game-status").title = message;
  }

  function acceptWorldModules(value) {
    const next = gameSettings.decodeModules(value);
    if (moduleValues?.["inventory-hud"] && next["inventory-hud"] === false) inventorySnapshot = null;
    if (moduleValues?.["target-hud"] && next["target-hud"] === false) targetHud.reset();
    moduleValues = {...moduleValues, ...next};
  }

  async function gameAudio(request) {
    if (!desktopPreview || !host.gameAudio || audioPending) return;
    audioPending = true;
    audioStatus = "Проверяю звук…";
    renderCatalog();
    try {
      const response = await host.gameAudio(request);
      if (!response?.ok || !Number.isInteger(response.volume) || typeof response.muted !== "boolean") {
        throw new Error(response?.error || "Windows не вернула громкость игры.");
      }
      audioState = response;
      audioStatus = response.mixed ? "У аудиосессий игры разная громкость." : "";
    } catch (error) {
      audioState = null;
      audioStatus = error.message;
    } finally {
      audioPending = false;
      if (!inToolsPanel()) renderCatalog();
    }
  }

  async function requestGame(value) {
    if (gamePending) throw new Error("Подожди подтверждения предыдущей команды.");
    gamePending = true;
    const extra = gameSettings.ambienceChange(value) || gameSettings.moduleChange(value) || worldTuning.change(value);
    let answered = false;
    el("sync-game").disabled = true;
    showGameStatus("Ожидаю ответ мира…");
    try {
      const response = await host.gameSettings(value);
      if (response?.error) throw new Error(response.error);
      if (extra?.type === "ambience") ambienceValues = gameSettings.decodeAmbience(response?.value);
      else if (extra?.type === "modules") acceptWorldModules(response?.value);
      else if (extra?.type === "tuning") {
        if (response?.value !== value) throw new Error("Мир вернул другое значение визуала.");
        tuningValues = {...tuningValues, [extra.key]:extra.code};
        tuningDrafts.delete(extra.key);
      } else gameValues = gameSettings.decode(response?.value);
      answered = true;
      el("sync-game").textContent = "Обновить из мира";
      showGameStatus("Мир подключён");
      const flags = extra?.type === "ambience" ? ambienceValues : moduleValues;
      const matched = extra && extra.type !== "tuning" ? flags[extra.id] === extra.enabled : !value || response.value === value;
      if (!matched) throw new Error("Мир вернул другие значения. Показаны подтверждённые настройки.");
      return response.value;
    } catch (error) {
      if (!answered && !extra) {
        gameValues = null;
        ambienceValues = null;
        moduleValues = null;
        tuningValues = null;
        tuningDrafts.clear();
        inventorySnapshot = null;
        targetHud.reset();
        el("sync-game").textContent = "Связать с миром";
      }
      showGameStatus(error.message);
      throw error;
    } finally {
      gamePending = false;
      el("sync-game").disabled = false;
      syncWorldHud();
      if (!inToolsPanel()) renderCatalog();
    }
  }

  async function applyGameChanges(changes) {
    if (!gameValues) throw new Error("Сначала свяжи ClickGUI с миром кнопкой в верхней панели.");
    const next = structuredClone(gameValues);
    let figure = null;
    for (const {id,field,value} of changes) {
      if (!gameSettings.accepts(id,field,value)) throw new Error("Эта настройка пока недоступна в ванильном мире.");
      next[id][field] = value;
      if (id === "reaper" && field === "variant") figure = value;
    }
    const result = await requestGame(gameSettings.encode(next));
    if (figure !== null) await applyFigureFlags(figure);
    return result;
  }

  // Extra figures are world-module flags; picking any figure sets exactly one of them (or none for the base three).
  async function applyFigureFlags(figure) {
    const wanted = Object.fromEntries(gameSettings.extraFigures.map(name => [gameSettings.extraFigureId(name), name === figure]));
    for (const [id,enabled] of Object.entries(wanted)) {
      if (moduleValues?.[id] === undefined) {
        if (enabled) throw new Error("Для этой фигуры нужен актуальный датапак: пересобери и обнови RIMVISUALS-Effects.");
        continue;
      }
      if (moduleValues[id] !== enabled) await requestGame(gameSettings.moduleCommand(id,enabled));
    }
  }

  function readSettings() {
    let saved;
    try { saved = JSON.parse(localStorage.getItem(storeKey)); } catch { /* file storage may be disabled */ }
    applySettings(saved);
  }

  function applySettings(saved) {
    const integer = (value, fallback, min, max) => Number.isFinite(value) ? Math.max(min, Math.min(max, Math.round(value))) : fallback;
    for (const module of modules) {
      const old = saved?.[module.id];
      settings[module.id] = {
        enabled: !module.preset && !module.camera && (typeof old?.enabled === "boolean" ? old.enabled : !module.ui && !module.ambient),
        favorite: old?.favorite === true,
        size: Number.isFinite(old?.size) ? Math.max(.6, Math.min(1.5, old.size)) : 1,
        duration: Number.isFinite(old?.duration) ? Math.max(.5, Math.min(1.8, old.duration)) : 1,
        opacity: Number.isFinite(old?.opacity) ? Math.max(.25, Math.min(1, old.opacity)) : .95,
        color: /^#[a-f\d]{6}$/i.test(old?.color || "") ? old.color : module.color,
        variant: module.variants?.find(([id]) => id === old?.variant)?.[0] ?? module.id,
      };
      if (module.preset) settings[module.id].preset = resourcePresets.normalize(module.preset,old?.preset);
      if (module.preset === "water") settings[module.id].fogPreset = resourcePresets.normalize("water-fog",old?.fogPreset);
      if (module.id === "inventory-hud") settings[module.id].includeHotbar = old?.includeHotbar === true;
      if (module.id === "reticle") Object.assign(settings[module.id], {
        length:integer(old?.length,5,1,20),
        gap:integer(old?.gap,3,0,12),
        thickness:integer(old?.thickness,1,1,5),
        dot:old?.dot !== false,
      });
      if (module.id === "performance") Object.assign(settings.performance, {
        targetFps:integer(old?.targetFps,60,30,144), adaptive:old?.adaptive !== false,
        reduced:old?.reduced === true,
      });
      if (module.server) {
        for (const [key] of serverFields) settings[module.id][key] = typeof old?.[key] === "string" ? old[key].slice(0,160) : "";
      }
      if (module.id === "zoom") Object.assign(settings.zoom, {
        key:typeof old?.key === "string" && /^(?:[A-Z0-9]|F(?:[1-9]|1[0-2]))$/.test(old.key) ? old.key : "C",
        factor:Number.isFinite(old?.factor) ? Math.min(4,Math.max(1.25,old.factor)) : 2,
      });
    }
    const handFinish = saved?.["hand-color"]?.preset ?? saved?.["hand-glow"]?.preset;
    settings["hand-color"].preset = settings["hand-glow"].preset = resourcePresets.normalize("hand-finish",handFinish);
    syncHud();
  }

  function motionReduced() {
    return reducedMotion.matches || Boolean(settings.performance?.enabled && settings.performance.reduced);
  }

  function overlayBudget() {
    const performance = settings.performance;
    if (!performance.enabled) return {particles:24,scenes:24,pixels:2};
    if (performance.variant === "light" || (performance.adaptive && measuredFps !== null && measuredFps < performance.targetFps)) {
      return {particles:8,scenes:8,pixels:1};
    }
    return performance.variant === "full" ? {particles:32,scenes:26,pixels:2} : {particles:16,scenes:16,pixels:1.5};
  }

  function syncHud() {
    const active = shell.view === "visuals";
    const budget = overlayBudget();
    effects.configure(budget);
    document.body.toggleAttribute("data-rim-reduced", motionReduced());
    hud.render(settings, !shell.overlay, active, budget.particles);
    playerHud.render(settings, {active, demo:!shell.overlay});
    playerHud.bindings(settings.zoom.enabled ? [{label:"Zoom",key:settings.zoom.key}] : []);
    const zoom = {enabled:desktopPreview && active && settings.zoom.enabled,key:settings.zoom.key,factor:settings.zoom.factor};
    const zoomKey = JSON.stringify(zoom);
    if (zoomKey !== sentZoom) {
      sentZoom = zoomKey;
      zoomStatus = "";
      host?.zoomChanged?.(zoom);
    }
    serverHud.render(settings, desktopPreview && active);
    inventoryHud.includeHotbar(settings["inventory-hud"].includeHotbar);
    syncWorldHud();
    updateServerRules();
    const showFps = desktopPreview && active && (settings["info-hud"].enabled || settings["performance-hud"].enabled ||
      (settings.performance.enabled && settings.performance.adaptive && settings.performance.variant !== "light"));
    if (showFps !== fpsWanted) {
      fpsWanted = showFps;
      if (!showFps) hud.setFps(null);
      if (!showFps) playerHud.fps(null);
      if (!showFps) measuredFps = null;
      host?.fpsChanged?.(showFps);
    }
    const showPerformance = desktopPreview && active && settings["performance-hud"].enabled;
    if (showPerformance !== performanceWanted) {
      performanceWanted = showPerformance;
      if (!showPerformance) playerHud.processMetrics(null);
      host?.performanceChanged?.(showPerformance);
    }
  }

  function syncWorldHud() {
    const linked = Boolean(shell.overlay && shell.view === "visuals" && gameValues);
    targetHud.enable(linked && moduleValues?.["target-hud"] === true);
    const enabled = linked && moduleValues?.["inventory-hud"] === true;
    inventoryHud.enable(enabled);
    if (!enabled) renderedInventory = null;
    else if (inventorySnapshot !== renderedInventory) {
      if (inventorySnapshot === null) inventoryHud.reset();
      else inventoryHud.update(inventorySnapshot);
      renderedInventory = inventorySnapshot;
    }
  }

  function updateServerRules() {
    if (!desktopPreview || !host.serverRulesChanged) return;
    const rules = Object.fromEntries(servers.map(([id]) => {
      const entry = settings[`${id}-helper`];
      return [id, {enabled:shell.view === "visuals" && entry.enabled,
        notifications:settings[`${id}-notices`].enabled,
        ...Object.fromEntries(serverFields.map(([key]) => [key,entry[key]]))}];
    }));
    const json = JSON.stringify(rules);
    if (json === sentServerRules) return;
    sentServerRules = json;
    host.serverRulesChanged(rules);
  }

  function loadProfile(saved) {
    applySettings(saved);
    effects.clear();
    saveSettings();
  }

  function applyJarvis(proposal) {
    if (hasGameBridge()) return applyGameJarvis(proposal);
    if (proposal.profile) {
      loadProfile(proposal.profile.modules);
      return `Загружен «${proposal.profile.name}».`;
    }
    if (proposal.changes.some(({id,field,old}) => settings[id][field] !== old)) {
      throw new Error("Настройки изменились с момента запроса. Создай новую карточку.");
    }
    const next = structuredClone(settings);
    for (const {id,field,value} of proposal.changes) next[id][field] = value;
    if (proposal.saveName) preferences.saveProfile(proposal.saveName, next);
    loadProfile(next);
    return proposal.saveName ? `Настройки применены. Сохранён «${proposal.saveName}».` : "Настройки применены.";
  }

  function jarvisWorldSettings() {
    if (!gameValues) return null;
    const values = {...settings, ...gameValues};
    if (values.reaper) values.reaper = {...values.reaper, variant: gameSettings.currentFigure(gameValues, moduleValues)};
    for (const {id} of modules) {
      const flags = gameSettings.isWorldModule(id) ? moduleValues : gameSettings.isAmbience(id) ? ambienceValues : undefined;
      if (flags !== undefined) values[id] = flags ? {enabled:flags[id]} : undefined;
    }
    return values;
  }

  function worldToggleCommand(id, enabled) {
    if (typeof enabled !== "boolean") return null;
    if (gameSettings.isWorldModule(id) && typeof moduleValues?.[id] === "boolean") return gameSettings.moduleCommand(id,enabled);
    if (gameSettings.isAmbience(id) && typeof ambienceValues?.[id] === "boolean") return gameSettings.ambienceCommand(id,enabled);
    return null;
  }

  function canChangeInJarvis(id, field, value) {
    if (gameValues && Object.hasOwn(gameValues,id)) return gameSettings.accepts(id,field,value);
    if (gameSettings.isWorldModule(id) || gameSettings.isAmbience(id)) return field === "enabled" && worldToggleCommand(id,value) !== null;
    const module = modules.find(item => item.id === id);
    return Boolean(module && !module.worldMenu && !module.audio && Object.hasOwn(settings[id],field));
  }

  async function applyWorldToggles(toggles) {
    const entries = Object.entries(toggles ?? {});
    let applied = 0;
    for (const [id, enabled] of entries) {
      const command = worldToggleCommand(id,enabled);
      try {
        if (!gameValues || command === null) throw new Error("Связь с настройками мира потеряна.");
        const flags = gameSettings.isAmbience(id) ? ambienceValues : moduleValues;
        if (flags[id] !== enabled) await requestGame(command);
        applied++;
      } catch (error) {
        throw new Error(`${error.message} Мир подтвердил ${applied} из ${entries.length} дополнительных изменений.`);
      }
    }
  }

  async function applyGameJarvis(proposal) {
    if (!gameValues) throw new Error("Свяжи ClickGUI с миром кнопкой в верхней панели.");
    if (proposal.profile) {
      if (!proposal.profile.game) throw new Error("Этот конфиг сохранён для предпросмотра Loader.");
      for (const [id, enabled] of Object.entries(proposal.profile.worldToggles ?? {})) {
        if (worldToggleCommand(id,enabled) === null) throw new Error("Свяжи ClickGUI с миром с актуальным датапаком для загрузки этого конфига.");
      }
      const tuning = Object.entries(proposal.profile.worldTuning ?? {});
      for (const [key,code] of tuning) {
        if (!tuningValues?.[key]) throw new Error("Для загрузки визуалов из этого конфига нужен актуальный датапак.");
        worldTuning.command(key,code);
      }
      await requestGame(proposal.profile.game);
      await applyWorldToggles(proposal.profile.worldToggles);
      for (const [key,code] of tuning) {
        if (tuningValues[key] !== code) await requestGame(worldTuning.command(key,code));
      }
      loadProfile(proposal.profile.modules);
      return `Игра загрузила «${proposal.profile.name}».`;
    }
    const current = jarvisWorldSettings();
    if (proposal.changes.some(({id,field,old}) => current[id]?.[field] !== old)) {
      throw new Error("Настройки мира изменились. Создай новую карточку.");
    }
    const base = [];
    const toggles = {};
    const local = [];
    for (const change of proposal.changes) {
      const {id,field,value} = change;
      if (!canChangeInJarvis(id,field,value)) throw new Error("Настройка стала недоступна. Создай новую карточку.");
      if (gameSettings.accepts(id,field,value)) base.push(change);
      else if (field === "enabled" && worldToggleCommand(id,value) !== null) toggles[id] = value;
      else local.push(change);
    }
    if (base.length) await applyGameChanges(base);
    await applyWorldToggles(toggles);
    if (local.length) {
      const next = structuredClone(settings);
      for (const {id,field,value} of local) next[id][field] = value;
      loadProfile(next);
    }
    if (proposal.saveName) {
      const value = await requestGame(0);
      preferences.saveProfile(proposal.saveName, settings, value, {...ambienceValues, ...moduleValues}, tuningValues ?? undefined);
      return `Настройки мира сохранены как «${proposal.saveName}».`;
    }
    return base.length || Object.keys(toggles).length ? "Minecraft подтвердил изменения." : "Настройки оверлея применены.";
  }

  function saveSettings() {
    try { localStorage.setItem(storeKey, JSON.stringify(settings)); } catch { /* settings still apply to this session */ }
  }

  function paintMotion() {
    const p = 1 - (1 - shell.progress) ** 3;
    el("gui").style.opacity = p;
    el("gui").style.transform = `translateY(${9 * (1 - p)}px) scale(${.989 + .011 * p})`;
    el("gui-shade").style.opacity = p;
  }

  function animate(now) {
    frame = 0;
    const end = shell.open ? 1 : 0;
    const delta = (now - previousFrame) / (shell.open ? 215 : 170);
    shell.progress = Math.max(0, Math.min(1, shell.progress + delta * (shell.open ? 1 : -1)));
    previousFrame = now;
    paintMotion();
    if (shell.progress !== end) frame = requestAnimationFrame(animate);
  }

  function setOpen(open, returnFocus = false, previewMs = 0) {
    shell.open = open;
    inventoryHud.visible(!open);
    targetHud.visible(!open);
    el("gui").inert = !open;
    el("gui").setAttribute("aria-hidden", String(!open));
    el("toggle-gui").setAttribute("aria-expanded", String(open));
    el("toggle-gui").lastElementChild.textContent = open ? "Закрыть ClickGUI" : "Открыть ClickGUI";
    if (desktopPreview) host.menuChanged(open, previewMs);
    if (returnFocus && !open && !shell.overlay) el("toggle-gui").focus({preventScroll: true});
    if (motionReduced()) {
      cancelAnimationFrame(frame);
      frame = 0;
      shell.progress = Number(open);
      paintMotion();
    } else if (!frame) {
      previousFrame = performance.now();
      frame = requestAnimationFrame(animate);
    }
  }

  function view(name, openMenu = true) {
    shell.view = name;
    el("home").hidden = name !== "home" && name !== "skin";
    el("loader-controls").hidden = name === "skin";
    el("skin-controls").hidden = name !== "skin";
    el("visuals").hidden = name !== "visuals";
    syncHud();
    for (const button of document.querySelectorAll("[data-view]")) {
      if (button.dataset.view === name) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    }
    if (name !== "visuals") el("open-jarvis").removeAttribute("aria-current");
    if (name === "visuals") {
      renderCatalog();
      if (openMenu) setOpen(true);
    } else {
      effects.clear();
      setOpen(false);
    }
  }

  function playPreview(id) {
    const module = moduleById.get(id);
    if (!module || module.ui || module.camera || (module.preset && !module.preview) || (shell.overlay && !desktopPreview)) return;
    shell.selected = id;
    const item = settings[id];
    const color = item.preset?.color ?? item.preset?.fogColor ?? item.color;
    if (effects.play(item.variant, {...item, color, source: id})) setOpen(false, false, effects.durationMs(item.variant, item.duration));
  }

  function setExpanded(id) {
    shell.expanded = shell.expanded === id ? null : id;
    if (id !== "reticle") shell.selected = id;
    const selected = moduleById.get(shell.selected);
    el("play-effect").disabled = Boolean(selected?.camera || selected?.preset && !selected.preview);
    for (const row of el("module-list").querySelectorAll(".module")) {
      const open = row.dataset.id === shell.expanded;
      row.toggleAttribute("data-selected", row.dataset.id === shell.selected);
      row.toggleAttribute("data-expanded", open);
      row.querySelector(".row-title").setAttribute("aria-expanded", String(open));
      const details = row.querySelector(".details");
      details.classList.toggle("is-open", open);
      details.inert = !open;
    }
  }

  function button(className, text) {
    const item = document.createElement("button");
    item.type = "button";
    item.className = className;
    item.textContent = text;
    return item;
  }

  function createCard(module) {
    const item = settings[module.id];
    const live = liveFields(module.id);
    const inWorld = usesWorld(module);
    const unavailable = shell.overlay && inWorld && (!hasGameBridge() || !gameValues);
    const demoOnly = shell.overlay && !inWorld && !module.ui && !module.ambient && !module.audio && !module.preset && !module.camera;
    const separateJumpPack = shell.overlay && sessionScope?.version === "1.21.4" && module.id === "jump";
    const compatibility = separateJumpPack
      ? "Установи пакет JumpCircles для 1.21.4 в мир и введи /trigger rv14.menu в игровом чате."
      : sessionScope?.version !== "1.21.11" && unavailable ? `Для этого эффекта нужен мир Minecraft 1.21.11 (сейчас ${sessionScope?.version}).` : worldNotice();
    const open = shell.expanded === module.id;
    const li = document.createElement("li");
    li.className = "module";
    li.dataset.id = module.id;
    if (unavailable) li.dataset.availability = "world";
    else if (demoOnly) li.dataset.availability = "preview";
    li.toggleAttribute("data-selected", shell.selected === module.id);
    li.toggleAttribute("data-expanded", open);
    const row = document.createElement("div");
    row.className = "row";
    const title = button("row-title", "");
    const label = document.createElement("span");
    label.className = "title-copy";
    label.textContent = module.name;
    title.title = module.name;
    const arrow = document.createElement("span");
    arrow.className = "arrow";
    arrow.textContent = "⌄";
    arrow.setAttribute("aria-hidden", "true");
    title.append(label);
    if (unavailable || demoOnly || shell.overlay && (module.preset || module.camera)) {
      const status = document.createElement("span");
      status.className = "module-availability";
      if (unavailable) {
        status.textContent = separateJumpPack ? "Пакет" : sessionScope?.version !== "1.21.11" ? "1.21.11" : "Мир";
        status.title = compatibility;
      } else if (demoOnly) {
        status.textContent = "Демо";
        status.title = "Только предпросмотр";
      } else if (module.preset) {
        status.textContent = "Пакет";
        status.title = "Экспорт и установка пакета для 1.21.11";
      } else {
        status.textContent = "Профиль";
        status.title = "Настройка профиля Minecraft 1.21.11";
      }
      title.append(status);
    }
    title.append(arrow);
    title.setAttribute("aria-expanded", String(open));
    title.setAttribute("aria-controls", `details-${module.id}`);
    title.addEventListener("click", () => setExpanded(module.id));
    const toggle = button("switch", "");
    toggle.setAttribute("role", "switch");
    toggle.setAttribute("aria-label", module.name);
    const worldModule = hasGameBridge() && gameSettings.isWorldModule(module.id);
    const worldOnly = module.worldMenu && (shell.overlay || (!module.ui && !module.preview));
    let current = item.enabled;
    if (module.audio) current = Boolean(audioState && !audioState.muted);
    else if (worldModule) current = moduleValues?.[module.id];
    else if (worldOnly) current = false;
    else if (module.ambience) current = ambienceValues?.[module.id];
    else if (live) current = gameValues?.[module.id]?.enabled;
    toggle.setAttribute("aria-checked", String(current ?? false));
    if (module.ambience && (!gameValues || !ambienceValues)) {
      toggle.disabled = true;
      toggle.title = "Свяжи ClickGUI с миром с актуальным датапаком.";
    }
    if (worldOnly && !worldModule) {
      toggle.disabled = true;
      toggle.title = "Управляется из меню G в игре.";
    }
    if (worldModule && (!gameValues || typeof moduleValues?.[module.id] !== "boolean")) {
      toggle.disabled = true;
      toggle.title = "Свяжи ClickGUI с миром с актуальным датапаком.";
    }
    if (module.audio) toggle.disabled = !audioState || audioPending;
    if (unavailable || demoOnly) {
      toggle.disabled = true;
      toggle.setAttribute("aria-checked","false");
      toggle.title = demoOnly ? "Только предпросмотр" : compatibility;
    }
    toggle.addEventListener("click", () => {
      if (module.audio) {
        gameAudio({op:"set",muted:!audioState.muted});
        return;
      }
      if (module.ambience) {
        requestGame(gameSettings.ambienceCommand(module.id, !ambienceValues?.[module.id])).catch(error => showGameStatus(error.message));
        return;
      }
      if (worldModule) {
        requestGame(gameSettings.moduleCommand(module.id, !moduleValues?.[module.id])).catch(error => showGameStatus(error.message));
        return;
      }
      if (live) {
        applyGameChanges([{id:module.id,field:"enabled",value:!gameValues?.[module.id]?.enabled}]).catch(error => showGameStatus(error.message));
        return;
      }
      item.enabled = !item.enabled;
      toggle.setAttribute("aria-checked", String(item.enabled));
      if (module.ui || module.ambient) syncHud();
      if (!item.enabled) effects.clear(module.id);
      saveSettings();
    });
    const favorite = button("favorite", item.favorite ? "★" : "☆");
    favorite.setAttribute("aria-label", `Избранное · ${module.name}`);
    favorite.setAttribute("aria-pressed", String(item.favorite));
    favorite.addEventListener("click", () => {
      item.favorite = !item.favorite;
      favorite.textContent = item.favorite ? "★" : "☆";
      favorite.setAttribute("aria-pressed", String(item.favorite));
      saveSettings();
      if (shell.category === "favorites") renderCatalog();
    });
    row.append(title, favorite);
    if (!module.preset && !module.camera && !module.manual && (!module.audio || desktopPreview)) row.append(toggle);
    const details = document.createElement("div");
    details.className = open ? "details is-open" : "details";
    details.id = `details-${module.id}`;
    details.inert = !open;
    const clip = document.createElement("div");
    clip.className = "details-clip";
    const content = document.createElement("div");
    content.className = "details-content";
    if (module.preset === "hand-finish") content.dataset.presetScope = module.id;
    const description = document.createElement("p");
    description.textContent = module.description;
    content.append(description);
    if (unavailable) {
      const note = document.createElement("p");
      note.className = "compat-note";
      note.textContent = compatibility;
      content.append(note);
    }
    if (module.id === "inventory-hud") {
      const label = document.createElement("label");
      label.className = "detail-row";
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = item.includeHotbar;
      checkbox.addEventListener("change", () => {
        item.includeHotbar = checkbox.checked;
        inventoryHud.includeHotbar(item.includeHotbar);
        saveSettings();
      });
      label.append(checkbox,"Показывать хотбар");
      content.append(label);
    } else if (module.camera) appendHurtCamera(content);
    else if (module.preset) {
      resourcePresets.render(content, module.preset, item.preset, saveSettings, host?.exportResourcePreset,
        module.preview ? () => playPreview(module.id) : null);
      if (module.preset === "water") resourcePresets.render(content,"water-fog",item.fogPreset,saveSettings,host?.exportResourcePreset,null);
    } else if (!worldOnly && !unavailable) {
      if (module.audio) {
        appendAudioControls(content);
        if (host?.soundOptions) appendSoundOptions(content);
      }
      else if (module.server) appendServerControls(content, module, item);
      else if (live) appendLiveControls(content,module);
      else if (module.ui) appendHudControls(content, module, item);
      else if (!module.ambience) appendEffectControls(content, module, item);
    }
    const tune = worldTuning.spec(tuneModules[module.id]);
    if (hasGameBridge() && tune) appendWorldTuning(content,tune);
    clip.append(content);
    details.append(clip);
    li.append(row, details);
    return li;
  }

  function appendWorldTuning(content, spec) {
    const panel = document.createElement("fieldset");
    panel.className = "preset-controls world-tuning";
    panel.dataset.tune = spec.key;
    const legend = document.createElement("legend");
    legend.textContent = "Настройки в Minecraft";
    panel.append(legend);
    content.append(panel);
    const confirmed = gameValues && tuningValues?.[spec.key];
    if (!confirmed) {
      const help = document.createElement("p");
      help.textContent = gameValues ? "Установи актуальный датапак и обнови данные из мира." : "Свяжи ClickGUI с миром.";
      panel.append(help);
      return;
    }
    let draft = tuningDrafts.get(spec.key);
    if (draft?.base !== confirmed) {
      draft = {base:confirmed, values:[...String(confirmed).slice(1)]};
      tuningDrafts.set(spec.key,draft);
    }
    const apply = button("secondary","Применить в мире");
    const currentCode = () => Number(`1${draft.values.join("")}`);
    const updateApply = () => { apply.disabled = gamePending || currentCode() === confirmed; };
    for (const [index,[key,title,options]] of spec.fields.entries()) {
      const row = document.createElement("label");
      row.className = "detail-row";
      const label = document.createElement("span");
      label.textContent = title;
      const input = document.createElement("select");
      input.dataset.field = key;
      input.replaceChildren(...options.map((option,position) => new Option(option,String(position + 1))));
      input.value = draft.values[index];
      input.disabled = gamePending;
      input.addEventListener("change", () => {
        draft.values[index] = input.value;
        updateApply();
      });
      row.append(label,input);
      panel.append(row);
    }
    updateApply();
    apply.addEventListener("click", () => {
      apply.disabled = true;
      requestGame(worldTuning.command(spec.key,currentCode())).catch(error => showGameStatus(error.message));
    });
    panel.append(apply);
  }

  function appendHurtCamera(content) {
    const status = document.createElement("p");
    status.setAttribute("role","status");
    if (!host?.hurtCamera) {
      status.textContent = "В игре открой «Настройки → Специальные возможности → Наклон при уроне».";
      content.append(status);
      return;
    }
    const actions = document.createElement("div");
    actions.className = "preset-actions";
    const choose = button("secondary","Выбрать options.txt");
    const save = button("secondary","Сохранить наклон");
    const row = document.createElement("div");
    row.className = "detail-row";
    const label = document.createElement("label");
    const strength = document.createElement("input");
    const value = document.createElement("output");
    strength.id = "hurt-camera-strength";
    strength.type = "range";
    strength.min = 0;
    strength.max = 100;
    label.htmlFor = strength.id;
    label.textContent = "Сила наклона";
    value.setAttribute("for",strength.id);
    strength.addEventListener("input", () => { value.textContent = `${strength.value}%`; });
    row.append(label,strength,value);
    actions.append(choose,save);
    content.append(row,actions,status);

    function update(message) {
      choose.disabled = cameraBusy;
      strength.disabled = save.disabled = cameraBusy || !cameraProfile;
      row.hidden = save.hidden = !cameraProfile;
      strength.value = cameraProfile?.value ?? 100;
      value.textContent = `${strength.value}%`;
      status.textContent = message || (cameraProfile ? `Профиль «${cameraProfile.profile}».` : "Закрой Minecraft и выбери файл настроек нужного профиля.");
    }

    async function run(request) {
      if (cameraBusy) return;
      cameraBusy = true;
      cameraStatus = "Проверяю файл настроек…";
      if (request.op === "choose") cameraProfile = null;
      update(cameraStatus);
      let message;
      try {
        const result = await host.hurtCamera(request);
        if (result?.cancelled) message = "Выбор файла отменён.";
        else if (result?.error) message = result.error;
        else if (Number.isInteger(result?.value)) {
          cameraProfile = result;
          if (result.saved) message = `Сохранено ${result.value}% для профиля «${result.profile}». Minecraft применит настройку при запуске.`;
        }
      } catch {
        message = "Не удалось открыть настройки Minecraft.";
      } finally {
        cameraBusy = false;
        cameraStatus = message ?? "";
        if (content.isConnected) update(cameraStatus);
        else if (shell.expanded === "hurt-camera" && !el("module-list").hidden) renderCatalog();
      }
    }

    choose.addEventListener("click", () => run({op:"choose"}));
    save.addEventListener("click", () => run({op:"save", value:Number(strength.value)}));
    update(cameraStatus);
  }

  function appendServerControls(content, module, item) {
    for (const [key,label] of serverFields) {
      const row = document.createElement("div");
      row.className = "detail-row";
      const caption = document.createElement("label");
      const input = document.createElement("input");
      input.id = `${module.id}-${key}`;
      input.type = "text";
      input.maxLength = 160;
      input.value = item[key];
      caption.htmlFor = input.id;
      caption.textContent = label;
      input.addEventListener("change", () => {
        item[key] = input.value.trim();
        updateServerRules();
        saveSettings();
      });
      row.append(caption,input);
      content.append(row);
    }
  }

  function appendAudioControls(content) {
    if (!desktopPreview) return;
    const read = button("secondary", audioPending ? "Проверяю…" : "Обновить громкость");
    read.disabled = audioPending;
    read.addEventListener("click", () => gameAudio({op:"read"}));
    if (audioState) {
      const row = document.createElement("div");
      row.className = "detail-row";
      const label = document.createElement("label");
      const slider = document.createElement("input");
      const output = document.createElement("output");
      slider.type = "range";
      slider.id = "game-audio-volume";
      slider.min = 0;
      slider.max = 100;
      slider.value = audioState.volume;
      slider.disabled = audioPending;
      label.htmlFor = slider.id;
      label.textContent = "Громкость";
      output.textContent = `${slider.value}%`;
      slider.addEventListener("input", () => { output.textContent = `${slider.value}%`; });
      slider.addEventListener("change", () => gameAudio({op:"set",volume:Number(slider.value)}));
      row.append(label, slider, output);
      content.append(row);
    }
    content.append(read);
    if (audioStatus) {
      const status = document.createElement("p");
      status.role = "status";
      status.textContent = audioStatus;
      content.append(status);
    }
  }

  function appendSoundOptions(content) {
    const categories = {
      master:"Общая", music:"Музыка", record:"Пластинки и нотные блоки", weather:"Погода",
      block:"Блоки", hostile:"Враждебные мобы", neutral:"Дружелюбные мобы", player:"Игроки",
      ambient:"Окружение", voice:"Голос", ui:"Интерфейс",
    };
    const panel = document.createElement("fieldset");
    panel.className = "preset-controls";
    const legend = document.createElement("legend");
    legend.textContent = "Громкость в профиле Minecraft";
    const rows = document.createElement("div");
    const actions = document.createElement("div");
    actions.className = "preset-actions";
    const choose = button("secondary","Выбрать options.txt");
    const save = button("secondary","Сохранить уровни звука");
    const status = document.createElement("p");
    status.setAttribute("role","status");
    actions.append(choose,save);
    panel.append(legend,rows,actions,status);
    content.append(panel);

    function updateButtons() {
      choose.disabled = soundOptionsBusy;
      save.hidden = !soundProfile;
      save.disabled = soundOptionsBusy || !Object.keys(soundDraft).length;
    }

    function update() {
      rows.replaceChildren();
      for (const [category,caption] of Object.entries(categories)) {
        if (!soundProfile || !Object.hasOwn(soundProfile.values,category)) continue;
        const row = document.createElement("label");
        row.className = "detail-row";
        const text = document.createElement("span");
        text.textContent = caption;
        const slider = document.createElement("input");
        slider.type = "range";
        slider.min = 0;
        slider.max = 100;
        slider.value = soundDraft[category] ?? soundProfile.values[category];
        slider.disabled = soundOptionsBusy;
        const amount = document.createElement("output");
        amount.textContent = `${slider.value}%`;
        slider.addEventListener("input", () => {
          const value = Number(slider.value);
          if (value === soundProfile.values[category]) delete soundDraft[category];
          else soundDraft[category] = value;
          amount.textContent = `${value}%`;
          updateButtons();
        });
        row.append(text,slider,amount);
        rows.append(row);
      }
      status.textContent = soundOptionsMessage || (soundProfile ? `Профиль «${soundProfile.profile}».` :
        "Закрой Minecraft и выбери файл настроек нужного профиля.");
      updateButtons();
    }

    async function run(op) {
      if (soundOptionsBusy) return;
      const request = op === "choose" ? {op} : {op,values:{...soundDraft}};
      if (op === "choose") {
        soundProfile = null;
        soundDraft = {};
      }
      soundOptionsBusy = true;
      soundOptionsMessage = "Проверяю файл настроек…";
      update();
      try {
        const result = await host.soundOptions(request);
        soundOptionsMessage = result?.error ?? (result?.cancelled ? "Выбор файла отменён." : "");
        if (result?.values) {
          soundProfile = result;
          soundDraft = {};
          if (result.saved) soundOptionsMessage = `Сохранено для профиля «${result.profile}». Minecraft применит уровни звука при запуске.`;
        }
      } catch {
        soundOptionsMessage = "Не удалось открыть настройки Minecraft.";
      } finally {
        soundOptionsBusy = false;
        if (content.isConnected) update();
        else if (shell.expanded === "sound-controller" && !el("module-list").hidden) renderCatalog();
      }
    }
    choose.addEventListener("click", () => run("choose"));
    save.addEventListener("click", () => run("save"));
    update();
  }

  function appendLiveControls(content, module) {
    const values = gameValues?.[module.id];
    const options = module.variants ?? (module.id === "jump" ? gameSettings.palettes.slice(1).map((color,index) => [color,["Мятный", "Огненный", "Сиреневый"][index]]) : null);
    if (!values || !options) return;
    const row = document.createElement("div");
    row.className = "detail-row";
    const field = module.id === "jump" ? "color" : "variant";
    const caption = document.createElement("label");
    const select = document.createElement("select");
    select.id = `game-${field}-${module.id}`;
    caption.htmlFor = select.id;
    caption.textContent = field === "color" ? "Цвет" : "Вариант";
    select.replaceChildren(...options.map(([value,label]) => new Option(label,value)));
    select.value = field === "variant" && module.id === "reaper" ? gameSettings.currentFigure(gameValues, moduleValues) : values[field];
    select.addEventListener("change", () => applyGameChanges([{id:module.id,field,value:select.value}]).catch(error => showGameStatus(error.message)));
    row.append(caption,select);
    content.append(row);
  }

  function appendEffectControls(content, module, item) {
    if (module.variants?.length) {
      const row = document.createElement("div");
      row.className = "detail-row";
      const select = document.createElement("select");
      select.id = `variant-${module.id}`;
      const label = document.createElement("label");
      label.htmlFor = select.id;
      label.textContent = module.id === "reaper" ? "Фигура" : "Модель";
      select.replaceChildren(...module.variants.map(([value, name]) => new Option(name, value)));
      select.value = item.variant;
      select.addEventListener("change", () => {
        item.variant = select.value;
        saveSettings();
      });
      row.append(label, select);
      content.append(row);
    }
    const scaleRow = document.createElement("div");
    scaleRow.className = "detail-row";
    const scale = document.createElement("input");
    scale.id = `scale-${module.id}`;
    scale.type = "range";
    scale.min = ".6";
    scale.max = "1.5";
    scale.step = ".01";
    scale.value = item.size;
    const label = document.createElement("label");
    label.htmlFor = scale.id;
    label.textContent = "Размер";
    const value = document.createElement("output");
    value.setAttribute("for", scale.id);
    value.textContent = item.size.toFixed(2);
    scale.addEventListener("input", () => {
      item.size = Number(scale.value);
      value.textContent = item.size.toFixed(2);
      if (module.ambient) syncHud();
      saveSettings();
    });
    const tintRow = document.createElement("div");
    tintRow.className = "detail-row";
    const tint = document.createElement("input");
    tint.id = `tint-${module.id}`;
    tint.type = "color";
    tint.value = item.color;
    const tintLabel = document.createElement("label");
    tintLabel.htmlFor = tint.id;
    tintLabel.textContent = "Цвет эффекта";
    tint.addEventListener("input", () => {
      item.color = tint.value;
      if (module.ambient) syncHud();
      saveSettings();
    });
    const durationRow = document.createElement("div");
    durationRow.className = "detail-row";
    const duration = document.createElement("input");
    duration.id = `duration-${module.id}`;
    duration.type = "range";
    duration.min = ".5";
    duration.max = "1.8";
    duration.step = ".05";
    duration.value = item.duration;
    const durationLabel = document.createElement("label");
    durationLabel.htmlFor = duration.id;
    durationLabel.textContent = "Длительность";
    const durationValue = document.createElement("output");
    durationValue.setAttribute("for", duration.id);
    durationValue.textContent = item.duration.toFixed(2) + "×";
    duration.addEventListener("input", () => {
      item.duration = Number(duration.value);
      durationValue.textContent = item.duration.toFixed(2) + "×";
      if (module.ambient) syncHud();
      saveSettings();
    });
    const preview = button("secondary preview-button", "Показать");
    preview.hidden = shell.overlay && !desktopPreview;
    preview.addEventListener("click", () => playPreview(module.id));
    scaleRow.append(label, scale, value);
    durationRow.append(durationLabel, duration, durationValue);
    tintRow.append(tintLabel, tint);
    content.append(scaleRow, durationRow, tintRow, preview);
  }

  function appendHudControls(content, module, item) {
    if (module.id === "zoom") {
      for (const [key,label] of [["key","Клавиша"],["factor","Увеличение"]]) {
        const row = document.createElement("div");
        row.className = "detail-row";
        const caption = document.createElement("label");
        const input = document.createElement("input");
        input.id = `zoom-${key}`;
        input.type = key === "key" ? "text" : "number";
        input.min = 1.25;
        input.max = 4;
        input.step = .25;
        input.maxLength = 3;
        input.value = item[key];
        caption.textContent = label;
        caption.htmlFor = input.id;
        input.addEventListener("change", () => {
          const value = input.value.trim().toUpperCase();
          if (key === "key" && /^(?:[A-Z0-9]|F(?:[1-9]|1[0-2]))$/.test(value)) item.key = value;
          if (key === "factor") item.factor = Math.max(1.25, Math.min(4, Number(value) || 2));
          input.value = item[key];
          syncHud();
          saveSettings();
        });
        row.append(caption,input);
        content.append(row);
      }
      if (zoomStatus) {
        const status = document.createElement("p");
        status.role = "status";
        status.textContent = zoomStatus;
        content.append(status);
      }
      return;
    }
    if (module.id === "performance") {
      appendPerformanceControls(content, module, item);
      return;
    }
    if (module.id === "aspect-ratio") {
      const row = document.createElement("div");
      row.className = "detail-row";
      const caption = document.createElement("label");
      const select = document.createElement("select");
      select.id = "aspect-ratio-format";
      caption.htmlFor = select.id;
      caption.textContent = "Пропорции";
      select.replaceChildren(...module.variants.map(([value,label]) => new Option(label,value)));
      select.value = item.variant;
      select.addEventListener("change", () => {
        item.variant = select.value;
        syncHud();
        saveSettings();
      });
      row.append(caption,select);
      content.append(row);
      return;
    }
    const ranges = [["size","Размер",.6,1.5,.01],["opacity","Прозрачность",.25,1,.01]];
    if (module.id === "reticle") ranges.push(["length","Длина луча",1,20,1], ["gap","Зазор",0,12,1], ["thickness","Толщина",1,5,1]);
    for (const [key, label, min, max, step] of ranges) {
      const controlRow = document.createElement("div");
      controlRow.className = "detail-row";
      const input = document.createElement("input");
      input.type = "range";
      input.id = `${key}-${module.id}`;
      input.min = min;
      input.max = max;
      input.step = step;
      input.value = item[key];
      const controlLabel = document.createElement("label");
      controlLabel.htmlFor = input.id;
      controlLabel.textContent = label;
      const value = document.createElement("output");
      value.setAttribute("for", input.id);
      value.textContent = item[key].toFixed(step === 1 ? 0 : 2);
      input.addEventListener("input", () => {
        item[key] = Number(input.value);
        value.textContent = item[key].toFixed(step === 1 ? 0 : 2);
        syncHud();
        saveSettings();
      });
      controlRow.append(controlLabel,input,value);
      content.append(controlRow);
    }
    if (["pulse-glow", "golden-apple-glow", "reticle"].includes(module.id)) {
      const row = document.createElement("div");
      row.className = "detail-row";
      const label = document.createElement("label");
      const input = document.createElement("input");
      input.id = `tint-${module.id}`;
      input.type = "color";
      input.value = item.color;
      label.htmlFor = input.id;
      label.textContent = module.id === "reticle" ? "Цвет прицела" : "Цвет свечения";
      input.addEventListener("input", () => {
        item.color = input.value;
        syncHud();
        saveSettings();
      });
      row.append(label,input);
      content.append(row);
    }
    if (module.id === "reticle") {
      const row = document.createElement("div");
      row.className = "detail-row";
      const label = document.createElement("label");
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.id = "dot-reticle";
      checkbox.checked = item.dot;
      label.htmlFor = checkbox.id;
      label.textContent = "Точка в центре";
      checkbox.addEventListener("change", () => {
        item.dot = checkbox.checked;
        syncHud();
        saveSettings();
      });
      row.append(label,checkbox);
      content.append(row);
    }
  }

  function appendPerformanceControls(content, module, item) {
    for (const [key,label] of [["variant","Режим"],["targetFps","Целевой FPS"],["adaptive","Адаптивный режим"],["reduced","Меньше движения"]]) {
      const row = document.createElement("div");
      row.className = "detail-row";
      const caption = document.createElement("label");
      caption.textContent = label;
      let control;
      if (key === "variant") {
        control = document.createElement("select");
        control.replaceChildren(...module.variants.map(([value,name]) => new Option(name,value)));
        control.value = item.variant;
      } else {
        control = document.createElement("input");
        control.type = key === "targetFps" ? "number" : "checkbox";
        control.min = 30;
        control.max = 144;
        control.value = item.targetFps;
        control.checked = item[key] === true;
      }
      control.id = `performance-${key}`;
      caption.htmlFor = control.id;
      control.addEventListener("change", () => {
        if (key === "variant") item.variant = control.value;
        else if (key === "targetFps") {
          item.targetFps = Math.max(30, Math.min(144, Math.round(Number(control.value) || 60)));
          control.value = item.targetFps;
        } else item[key] = control.checked;
        syncHud();
        saveSettings();
      });
      row.append(caption,control);
      content.append(row);
    }
  }

  function renderCatalog() {
    const query = el("search").value.trim().toLocaleLowerCase("ru");
    if (shell.view === "visuals" && shell.category === "assistant") {
      el("open-jarvis").setAttribute("aria-current","page");
      document.querySelector('[data-view="visuals"]').removeAttribute("aria-current");
    } else if (shell.view === "visuals") {
      el("open-jarvis").removeAttribute("aria-current");
      document.querySelector('[data-view="visuals"]').setAttribute("aria-current","page");
    }
    el("category-name").textContent = categoryNames.get(shell.category);
    const configuration = inToolsPanel();
    el("module-list").hidden = configuration;
    el("tools-panel").hidden = !configuration;
    el("catalog-search").hidden = configuration;
    el("catalog-count").textContent = "";
    if (configuration) {
      if (shell.category === "profiles") preferences.renderProfiles(el("tools-panel"), {
        save(name) {
          if (hasGameBridge()) return applyGameJarvis({changes:[],saveName:name});
          return `Сохранён «${preferences.saveProfile(name,settings)}».`;
        },
        load(profile) {
          if (hasGameBridge() && profile.game) return applyGameJarvis({profile});
          loadProfile(profile.modules);
          return `Загружен «${profile.name}».`;
        },
      });
      else if (shell.category === "assistant") jarvis.render(el("tools-panel"), {modules,settings:() => hasGameBridge() ? jarvisWorldSettings() : settings,
        live:hasGameBridge(),canChange:canChangeInJarvis,findProfile:preferences.findProfile,apply:applyJarvis});
      else preferences.renderThemes(el("tools-panel"));
      return;
    }
    const list = el("module-list");
    const scroll = list.scrollTop;
    const matches = modules.filter((module) => {
      const categoryMatches = shell.category === "all" || module.category === shell.category || (shell.category === "favorites" && settings[module.id].favorite);
      return categoryMatches && module.name.toLocaleLowerCase("ru").includes(query);
    });
    if (shell.overlay && !gameValues) {
      matches.sort((a,b) => Number(overlayModule(b))-Number(overlayModule(a)));
    }
    el("catalog-count").textContent = matches.length ? String(matches.length) : "";
    if (matches.length) {
      columnCount = Math.max(1, Math.min(2, Math.floor(list.clientWidth / 215)));
      list.style.setProperty("--columns", columnCount);
      const columns = Array.from({length:columnCount}, () => {
        const column = document.createElement("li");
        column.className = "module-column";
        const cards = document.createElement("ul");
        column.append(cards);
        return {column, cards, weight:0};
      });
      for (const module of matches) {
        const column = columns.reduce((selected, candidate) => candidate.weight < selected.weight ? candidate : selected);
        column.cards.append(createCard(module));
        column.weight += module.id === shell.expanded ? 5 : 1;
      }
      list.replaceChildren(...columns.map(({column}) => column));
    } else {
      const empty = document.createElement("li");
      empty.className = "empty";
      empty.textContent = query ? "По этому запросу ничего не найдено" : "В этом разделе пока нет доступных модулей";
      el("module-list").replaceChildren(empty);
    }
    list.scrollTop = scroll;
  }

  function setSessions(sessions, scanning = false) {
    knownSessions.clear();
    const select = el("game-select");
    const chosen = select.value;
    const valid = Array.isArray(sessions) ? sessions.filter((item) => typeof item?.id === "string" && item.id.length > 0 && typeof item.version === "string" && item.version) : [];
    for (const item of valid) knownSessions.set(item.id, item);
    if (knownSessions.size) {
      const entries = [...knownSessions.values()].map(item => ({
        id:item.id, label:`Minecraft ${item.version}${item.profile ? `  ·  ${item.profile}` : ""}`,
      }));
      select.replaceChildren(...entries.map(({id,label}, index) => {
        const duplicate = entries.some(entry => entry.id !== id && entry.label === label);
        return new Option(duplicate ? `${label} · окно ${index + 1} (PID ${knownSessions.get(id).pid ?? "?"})` : label, id);
      }));
      if (knownSessions.has(chosen)) select.value = chosen;
    } else if (host?.nativeLoader) {
      select.replaceChildren(new Option(scanning ? "Поиск окна…" : "Открытых окон Minecraft нет", ""));
    } else {
      select.replaceChildren(...versions.map((version) => new Option(`Minecraft ${version}`, version)));
    }
    if (host?.nativeLoader && !shell.session && !shell.connecting) {
      el("connect").disabled = !knownSessions.size;
      el("session").dataset.state = scanning ? "checking" : "idle";
      el("session").lastElementChild.textContent = scanning ? "Поиск игры" : knownSessions.size ? "Окно найдено" : "Minecraft не найден";
    }
    updateEdition();
  }

  function updateEdition() {
    const version = shell.session?.version ?? knownSessions.get(el("game-select").value)?.version;
    el("game-edition").textContent = version ? "MINECRAFT JAVA EDITION · " + version : "MINECRAFT JAVA EDITION";
  }

  function adoptSession(result) {
    shell.session = result;
    const full = result.version === "1.21.11";
    el("session").dataset.state = "connected";
    el("session").lastElementChild.textContent = result.version + (full ? " · Оверлей" : " · Только оверлей");
    el("home-title").textContent = typeof result.playerName === "string" && result.playerName ? result.playerName : "Подключено";
    el("home-description").textContent = full ?
      "В игре нажми правый Shift. Для эффектов нужен датапак в мире." :
      "В игре нажми правый Shift. Для Kill Effect и других эффектов мира нужен Minecraft 1.21.11.";
    el("connect").firstChild.nodeValue = "В игру ";
    el("connect").disabled = false;
    el("disconnect").hidden = !host.disconnect;
    el("game-select").value = result.id;
    el("game-select").disabled = true;
    el("message").textContent = "";
    updateEdition();
  }

  function disconnected(message) {
    shell.session = null;
    setOverlayMode(false);
    effects.clear();
    hud.update(null);
    syncHud();
    el("session").dataset.state = "idle";
    el("session").lastElementChild.textContent = "Сессия не подключена";
    el("connect").firstChild.nodeValue = "CONNECT ";
    el("disconnect").hidden = true;
    el("game-select").disabled = false;
    el("home-title").textContent = "Подключение";
    el("home-description").textContent = "Войди в мир Minecraft и нажми правый Shift.";
    el("message").textContent = message;
    if (host?.nativeLoader) setSessions([...knownSessions.values()]);
  }

  async function connect() {
    if (shell.connecting) return;
    const message = el("message");
    if (shell.session) {
      if (!host?.focusGame) {
        message.textContent = "Перейди в подключённое окно Minecraft.";
        return;
      }
      try { message.textContent = (await host.focusGame(shell.session.id))?.error ?? ""; }
      catch { message.textContent = "Не удалось активировать окно игры."; }
      return;
    }
    const id = el("game-select").value;
    if (!host?.connect || !knownSessions.has(id)) {
      message.textContent = "Игровая сессия недоступна. В демо можно проверить меню и анимации.";
      return;
    }
    shell.connecting = true;
    el("connect").disabled = true;
    el("session").dataset.state = "checking";
    el("session").lastElementChild.textContent = "Проверка окна";
    message.textContent = `Проверяю выбранное окно Minecraft ${knownSessions.get(id).version}…`;
    try {
      const result = await host.connect(id);
      if (!result?.connected || result.id !== id || result.version !== knownSessions.get(id)?.version) throw new Error("Unconfirmed session");
      adoptSession(result);
    } catch {
      disconnected("Выбранное окно недоступно. Проверь, что Minecraft открыт.");
    } finally {
      shell.connecting = false;
      el("connect").disabled = Boolean(host?.nativeLoader && !shell.session && !knownSessions.size);
    }
  }

  function setOverlayMode(enabled) {
    const active = Boolean(enabled && (shell.session || desktopPreview));
    if (active !== shell.overlay) effects.clear();
    shell.overlay = active;
    document.body.classList.toggle("live-overlay", shell.overlay);
    el("stage").toggleAttribute("data-live", shell.overlay);
    showSessionScope();
    el("stage-label").textContent = active ? desktopPreview ? "Предпросмотр" : "Игровая сессия" : "Демо эффектов";
    if (shell.overlay) view("visuals", false);
    syncHud();
    setOpen(false);
    renderCatalog();
  }

  function onGameEvent(event) {
    if (event?.sessionId !== shell.session?.id || !shell.session || !shell.overlay) return false;
    if (event.type === "world-change" || event.type === "hud") {
      if (event.type === "world-change") effects.clear();
      hud.update(event.type === "hud" ? event.data : null);
      syncHud();
      return true;
    }
    const effectId = {death: "reaper", jump: "jump", hit: "hit", mace: "mace", trail: "trails"}[event.type];
    if (!Object.hasOwn(settings, effectId) || !settings[effectId].enabled) return false;
    if (!Number.isFinite(event.x) || !Number.isFinite(event.y)) return false;
    const settingsForEffect = settings[effectId];
    return effects.play(settingsForEffect.variant, {...settingsForEffect, source: effectId, x: event.x, y: event.y});
  }

  readSettings();
  preferences.applyTheme(preferences.readTheme());
  setSessions([], Boolean(host?.nativeLoader));
  document.querySelectorAll("[data-view]").forEach((control) => control.addEventListener("click", () => {
    view(control.dataset.view);
    if (control.dataset.view === "visuals" && shell.category === "assistant") document.querySelector('[data-category="visuals"]').click();
  }));
  document.querySelectorAll("[data-category]").forEach((control) => control.addEventListener("click", () => {
    shell.category = control.dataset.category;
    el("search").value = "";
    el("module-list").scrollTop = 0;
    for (const button of document.querySelectorAll("[data-category]")) button.removeAttribute("aria-current");
    control.setAttribute("aria-current", "true");
    renderCatalog();
  }));
  el("brand").addEventListener("click", () => view("home"));
  el("connect").addEventListener("click", connect);
  const nativeMenuKey = el("native-menu-key");
  nativeMenuKey.hidden = !host?.nativeMenuKey;
  nativeMenuKey.addEventListener("click", async () => {
    const status = el("message");
    nativeMenuKey.disabled = true;
    try {
      const chosen = await host.nativeMenuKey({op:"choose"});
      if (chosen?.cancelled) return;
      if (chosen?.error) throw new Error(chosen.error);
      if (!chosen?.binding) throw new Error("Не удалось прочитать быстрые действия Minecraft.");
      const saved = await host.nativeMenuKey({op:"save",binding:"worldMenu"});
      if (saved?.error) throw new Error(saved.error);
      if (!saved?.binding || saved.binding.rightShift) throw new Error("Не удалось освободить Right Shift для ClickGUI.");
      status.textContent = `Right Shift свободен для ClickGUI в профиле «${saved.profile}».`;
    } catch (error) {
      status.textContent = error.message;
    } finally {
      nativeMenuKey.disabled = false;
    }
  });
  el("game-select").addEventListener("change",updateEdition);
  el("disconnect").addEventListener("click", async () => {
    try {
      await host.disconnect();
      disconnected("Оверлей отключён.");
    } catch {
      el("message").textContent = "Не удалось отключить оверлей.";
    }
  });
  el("open-demo").addEventListener("click", () => view("visuals"));
  el("open-jarvis").addEventListener("click", () => {
    view("visuals");
    document.querySelector('[data-category="assistant"]').click();
    el("tools-panel").querySelector("input")?.focus({preventScroll:true});
  });
  el("close-gui").addEventListener("click", () => setOpen(false, true));
  el("sync-game").addEventListener("click", () => requestGame(0).catch(() => {}));
  el("toggle-gui").addEventListener("click", () => setOpen(!shell.open));
  el("play-effect").addEventListener("click", () => playPreview(shell.selected));
  el("search").addEventListener("input", renderCatalog);
  new ResizeObserver(() => {
    const width = el("module-list").clientWidth;
    const columns = Math.max(1, Math.min(2, Math.floor(width / 215)));
    if (width > 0 && columns !== columnCount && el("module-list").querySelector(".module")) renderCatalog();
  }).observe(el("module-list"));
  window.addEventListener("storage", (event) => {
    if (event.key === preferences.themeKey) preferences.applyTheme(preferences.readTheme());
    if (event.key === storeKey) {
      readSettings();
      effects.clear();
      if (shell.view === "visuals") renderCatalog();
    }
  });
  window.addEventListener("keydown", (event) => {
    if (shell.view !== "visuals" || event.repeat) return;
    if (event.code === "ShiftRight") { event.preventDefault(); setOpen(!shell.open); }
    if (event.code === "Escape" && shell.open) { event.preventDefault(); setOpen(false, true); }
  });

  window.rimvisualsUI = Object.freeze({
    setSessions,
    onGameEvent,
    setOverlayMode,
    toggleGui: () => shell.overlay && setOpen(!shell.open),
    disconnected: () => {
      disconnected("Связь с игрой потеряна.");
      view("home");
    },
  });
  if (host?.listSessions) {
    if (host.nativeLoader) document.body.classList.add("native-loader");
    host.onSessions?.(setSessions);
    host.onAutoConnect?.(adoptSession);
    host.onDisconnect?.((reason) => disconnected((reason || "Окно Minecraft закрыто.") + " Войди в мир и нажми правый Shift."));
    Promise.resolve().then(() => host.listSessions()).then(entries => setSessions(entries, entries === null && host.nativeLoader), () => {
      el("message").textContent = "Не удалось получить список игровых сессий.";
    });
  }
  if (desktopPreview) {
    document.body.classList.add("desktop-preview");
    setOverlayMode(true);
    host.onToggle(() => setOpen(!shell.open));
    host.onOpen(() => setOpen(true));
    host.onSessionScope?.(scope => {
      sessionScope = scope;
      showSessionScope();
      renderCatalog();
    });
    host.onCommandClose?.(() => setOpen(false));
    host.onFps?.(fps => {
      const next = fpsWanted && Number.isInteger(fps) && fps > 0 ? fps : null;
      const previousBudget = overlayBudget().scenes;
      measuredFps = next;
      if (overlayBudget().scenes !== previousBudget) syncHud();
      hud.setFps(fpsWanted ? fps : null);
      playerHud.fps(fpsWanted ? fps : null);
    });
    host.onPerformanceMetrics?.(metrics => playerHud.processMetrics(performanceWanted ? metrics : null));
    host.onPlayerSession?.(id => playerHud.session(id));
    host.onPlayerInput?.(input => playerHud.input(input));
    host.onServerState?.(state => serverHud.update(state));
    host.onZoomStatus?.(status => {
      zoomStatus = status;
      if (shell.category === "utility" && shell.expanded === "zoom") renderCatalog();
    });
    host.onGameReset?.(() => {
      gameValues = null;
      ambienceValues = null;
      moduleValues = null;
      tuningValues = null;
      tuningDrafts.clear();
      inventorySnapshot = null;
      renderedInventory = null;
      inventoryHud.reset();
      targetHud.reset();
      audioState = null;
      audioStatus = "";
      effects.clear("totem");
      hud.setAbsorption(0);
      syncHud();
      el("sync-game").textContent = "Связать с миром";
      showSessionScope();
      renderCatalog();
    });
    host.onGameVisual?.(event => {
      if (event.type === "hit-marker" || event.type === "damage-tint") {
        const config = settings[event.type];
        if (moduleValues?.[event.type] ?? config.enabled) {
          effects.clear(event.type);
          const motion = event.type === "damage-tint" ? {intensity:Math.min(1,event.amount / 4 + .3)} : undefined;
          effects.play(event.type, {...config, x:.5, y:.5, motion});
        }
      }
      if (event.type === "ambience") {
        ambienceValues = gameSettings.decodeAmbience(event.value);
        if (gameValues && !gamePending && !inToolsPanel()) renderCatalog();
      }
      if (event.type === "modules") {
        acceptWorldModules(event.value);
        syncWorldHud();
        if (gameValues && !gamePending && !inToolsPanel()) renderCatalog();
      }
      if (event.type === "inventory") {
        inventorySnapshot = event.slots;
        syncWorldHud();
      }
      if (event.type === "target") targetHud.update(event.target);
      if (event.type === "tuning") {
        tuningValues = event.values;
        if (gameValues && !gamePending && !inToolsPanel()) renderCatalog();
      }
      if (event.type === "absorption") {
        hud.setAbsorption(event.amount);
        syncHud();
      }
      if (event.type === "totem" && settings.totem.enabled) {
        const {color, duration, size} = settings.totem;
        const worldScale = event.scale ? [.68, .92, 1.25][event.size - 1] : .92;
        const quiet = motionReduced();
        effects.clear("totem");
        effects.play("totem", {x:.76, y:.71, size:Math.min(1.4, size * worldScale), color, duration,
          motion:{...event.style, fade:quiet || event.fade, scale:event.scale && !quiet, quiet}});
      }
    });
    host.onReset(() => {
      playerHud.input(null);
      effects.clear();
      setOpen(false);
    });
    host.onDemo?.(() => {
      setTimeout(() => setOpen(true), 900);
      setTimeout(() => el("module-list").querySelector('[data-id="reaper"] .preview-button')?.click(), 3800);
    });
  }
})();
