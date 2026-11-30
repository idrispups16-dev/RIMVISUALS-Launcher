(() => {
  "use strict";

  const keys = [
    ["w", "W", ["KeyW"]],
    ["a", "A", ["KeyA"]],
    ["s", "S", ["KeyS"]],
    ["d", "D", ["KeyD"]],
    ["space", "Space", ["Space"]],
    ["shift", "Shift", ["ShiftLeft", "ShiftRight"]],
    ["left", "ЛКМ", ["MouseLeft"]],
    ["right", "ПКМ", ["MouseRight"]],
  ];
  const clickButtons = {left: "MouseLeft", right: "MouseRight"};
  const fixedBindings = [
    {label: "ClickGUI", key: "Right Shift"},
    {label: "Настройки мира", key: "G"},
  ];
  const fpsHistoryLimit = 24;
  const fpsHistoryMs = 30_000;
  const telemetryFreshMs = 5_000;
  const defaultRatio = 21 / 9;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function setText(node, text) {
    if (node.textContent !== text) node.textContent = text;
  }

  function ratioFrom(value) {
    let ratio = value;
    if (typeof value === "string") {
      const match = /^\s*(\d+(?:\.\d+)?)\s*[:/]\s*(\d+(?:\.\d+)?)\s*$/.exec(value);
      ratio = match ? Number(match[1]) / Number(match[2]) : Number(value);
    }
    return Number.isFinite(ratio) && ratio >= 1 && ratio <= 4 ? ratio : defaultRatio;
  }

  function elapsedTime(ms) {
    const seconds = Math.max(0, Math.floor(ms / 1000));
    return [Math.floor(seconds / 3600), Math.floor(seconds / 60) % 60, seconds % 60]
      .map(value => String(value).padStart(2, "0")).join(":");
  }

  function boundedText(value, length) {
    return typeof value === "string" ? value.trim().slice(0, length) : "";
  }

  function memorySize(bytes) {
    const mebibytes = bytes / 1024 ** 2;
    if (mebibytes < 1024) return `${Math.round(mebibytes)} МиБ`;
    return `${(mebibytes / 1024).toFixed(1).replace(".", ",")} ГиБ`;
  }

  /**
   * Mounts the player HUD inside the existing game-stage HUD container.
   * render(settings, {active, demo}) applies the six module settings and visibility.
   * input({down, clicks}) receives a full snapshot of the supported DOM-style key codes.
   * MouseLeft and MouseRight identify the buttons. clicks.left/right are optional deltas.
   * Call input(null) when observation stops so pressed keys and click history are cleared.
   * fps(value) takes a game-reported sample. Use null when that feed is unavailable.
   * processMetrics({cpuPercent, workingSetBytes}) takes a Windows process sample.
   * Pass null to clear it when the selected process or its feed is unavailable.
   * session(id) tracks time since attaching to this world/window. Use null to disconnect.
   * bindings([{label, key}]) adds real user-supplied bindings after the built-in controls.
   */
  function createRIMVISUALSPlayerHud(container) {
    const layer = element("div", "rim-player-hud");
    layer.hidden = true;
    const rail = element("div", "rim-player-rail");
    const aspect = element("div", "rim-player-aspect");
    aspect.dataset.playerHud = "aspect-ratio";
    aspect.hidden = true;
    for (const edge of ["top", "right", "bottom", "left"]) {
      const bar = element("span", "rim-player-aspect-edge");
      bar.dataset.edge = edge;
      aspect.append(bar);
    }
    layer.append(aspect, rail);
    container.append(layer);

    const widgets = new Map([["aspect-ratio", aspect]]);
    function panel(id, label) {
      const node = element("div", "rim-player-panel");
      node.dataset.playerHud = id;
      node.hidden = true;
      node.setAttribute("aria-label", label);
      widgets.set(id, node);
      rail.append(node);
      return node;
    }

    const cpsPanel = panel("cps-hud", "Клики в секунду");
    const cps = Object.fromEntries(Object.entries({left: "ЛКМ", right: "ПКМ"}).map(([button, title]) => {
      const cell = element("span", "rim-player-cps-cell");
      const count = element("strong", "rim-player-number", "0");
      cell.append(count, element("span", "rim-player-muted", title));
      cpsPanel.append(cell);
      return [button, count];
    }));

    const keyPanel = panel("keystrokes-hud", "Нажатия клавиш");
    const keyGrid = element("div", "rim-player-keys");
    const keycaps = keys.map(([id, title, codes]) => {
      const keycap = element("kbd", "rim-player-key", title);
      keycap.dataset.key = id;
      keyGrid.append(keycap);
      return {keycap, codes};
    });
    keyPanel.append(keyGrid);

    const sessionPanel = panel("session-hud", "Время сессии");
    const elapsed = element("strong", "rim-player-number", "—");
    sessionPanel.append(element("span", "rim-player-muted", "Сессия"), elapsed);

    const performancePanel = panel("performance-hud", "Performance Monitor");
    const fpsMain = element("div", "rim-player-fps-main");
    const fpsValue = element("strong", "rim-player-number");
    const fpsUnit = element("span", "rim-player-muted", "FPS");
    fpsMain.append(fpsValue, fpsUnit);
    const fpsEmpty = element("span", "rim-player-muted", "Нет данных FPS");
    const fpsChart = element("div", "rim-player-fps-chart");
    const fpsBars = Array.from({length: fpsHistoryLimit}, () => element("span", "rim-player-fps-bar"));
    fpsChart.append(...fpsBars);
    const fpsDetails = element("div", "rim-player-fps-details");
    const fpsStats = ["Сред.", "Мин.", "Макс."].map(label => {
      const box = element("span", "rim-player-fps-stat");
      const value = element("strong", "rim-player-number");
      box.append(element("span", "rim-player-muted", label), value);
      fpsDetails.append(box);
      return value;
    });
    const processDetails = element("div", "rim-player-process-details");
    processDetails.hidden = true;
    const [cpuStat, memoryStat] = [
      ["ЦП", "Доля всех логических процессоров, занятая процессом Minecraft"],
      ["ОЗУ", "Рабочий набор процесса Minecraft в физической памяти Windows"],
    ].map(([label, title]) => {
      const box = element("span", "rim-player-fps-stat");
      const value = element("strong", "rim-player-number");
      box.title = title;
      box.append(element("span", "rim-player-muted", label), value);
      processDetails.append(box);
      return {box, value};
    });
    performancePanel.append(fpsMain, fpsEmpty, fpsChart, fpsDetails, processDetails);

    const bindingPanel = panel("hotkeys-hud", "Назначенные клавиши");
    const history = {left: [], right: []};
    let pressed = new Set();
    let inputReady = false;
    let fpsSamples = [];
    let processSample = null;
    let sessionId = null;
    let startedAt = 0;
    let timer;
    let preview = false;

    function refreshKeys() {
      if (keyPanel.hidden || layer.hidden) return;
      for (const {keycap, codes} of keycaps) {
        keycap.classList.toggle("is-pressed", codes.some(code => pressed.has(code)));
      }
    }

    function refreshClicks(now) {
      for (const [button, events] of Object.entries(history)) {
        while (events.length && now - events[0].time >= 1000) events.shift();
        if (!cpsPanel.hidden && !layer.hidden) {
          setText(cps[button], String(events.reduce((sum, event) => sum + event.count, 0)));
        }
      }
    }

    function refreshSession(now) {
      if (!sessionPanel.hidden && !layer.hidden) {
        setText(elapsed, sessionId && !preview ? elapsedTime(now - startedAt) : "—");
      }
    }

    function refreshFps(now) {
      const latest = fpsSamples.at(-1);
      if (latest && now - latest.time >= telemetryFreshMs) fpsSamples = [];
      if (performancePanel.hidden || layer.hidden) return;
      const values = preview ? [] : fpsSamples.map(sample => sample.value);
      fpsEmpty.hidden = values.length > 0;
      fpsMain.hidden = fpsChart.hidden = fpsDetails.hidden = !values.length;
      if (!values.length) return;
      setText(fpsValue, String(values.at(-1)));
      const min = Math.min(...values);
      const max = Math.max(...values);
      const mean = Math.round(values.reduce((sum, value) => sum + value, 0) / values.length);
      for (const [i, value] of [mean, min, max].entries()) setText(fpsStats[i], String(value));
      const offset = fpsBars.length - values.length;
      for (const [i, bar] of fpsBars.entries()) {
        const value = values[i - offset];
        bar.classList.toggle("is-sample", value !== undefined);
        bar.style.setProperty("--rim-player-fps-level", value === undefined ? "0%" : `${value / max * 100}%`);
      }
    }

    function refreshProcess(now) {
      if (processSample && now - processSample.time >= telemetryFreshMs) processSample = null;
      processDetails.hidden = preview || !processSample;
      if (processDetails.hidden) return;
      const {cpuPercent, workingSetBytes} = processSample;
      cpuStat.box.hidden = cpuPercent === null;
      memoryStat.box.hidden = workingSetBytes === null;
      if (!cpuStat.box.hidden) setText(cpuStat.value, `${String(Math.round(cpuPercent * 10) / 10).replace(".", ",")}%`);
      if (!memoryStat.box.hidden) setText(memoryStat.value, memorySize(workingSetBytes));
    }

    function refresh() {
      const now = performance.now();
      refreshClicks(now);
      refreshSession(now);
      if (fpsSamples.length && now - fpsSamples.at(-1).time >= telemetryFreshMs) refreshFps(now);
      if (processSample && now - processSample.time >= telemetryFreshMs) refreshProcess(now);
    }

    function render(settings, {active = false, demo = false} = {}) {
      preview = demo === true;
      layer.hidden = !active;
      for (const [id, widget] of widgets) {
        const module = settings?.[id];
        widget.hidden = module?.enabled !== true;
        if (widget.hidden) continue;
        widget.style.opacity = Number.isFinite(module.opacity) ? module.opacity : "";
        widget.style.setProperty("--rim-player-scale", Number.isFinite(module.size) ? module.size : 1);
        widget.style.setProperty("--rim-player-accent", /^#[a-f\d]{6}$/i.test(module.color ?? "") ? module.color : "");
      }
      const aspectSettings = settings?.["aspect-ratio"];
      aspect.style.setProperty("--rim-player-ratio", ratioFrom(aspectSettings?.ratio ?? aspectSettings?.variant));
      refreshKeys();
      refresh();
      refreshFps(performance.now());
      refreshProcess(performance.now());
      const timingVisible = active && [cpsPanel, sessionPanel, performancePanel].some(widget => !widget.hidden);
      if (timingVisible && timer === undefined) timer = setInterval(refresh, 100);
      if (!timingVisible && timer !== undefined) {
        clearInterval(timer);
        timer = undefined;
      }
    }

    function input(sample) {
      const now = performance.now();
      if (sample == null) {
        pressed.clear();
        inputReady = false;
        for (const events of Object.values(history)) events.length = 0;
      } else if (Array.isArray(sample.down)) {
        const next = new Set(sample.down);
        for (const [button, code] of Object.entries(clickButtons)) {
          const reported = sample.clicks?.[button];
          const count = Number.isInteger(reported) && reported >= 0 ? Math.min(reported, 100)
            : Number(inputReady && next.has(code) && !pressed.has(code));
          if (count) history[button].push({time: now, count});
        }
        pressed = next;
        inputReady = true;
      }
      refreshKeys();
      refreshClicks(now);
    }

    function fps(value) {
      const now = performance.now();
      if (Number.isInteger(value) && value > 0) {
        const latest = fpsSamples.at(-1);
        if (latest && now - latest.time >= telemetryFreshMs) fpsSamples = [];
        fpsSamples = fpsSamples.filter(sample => now - sample.time < fpsHistoryMs).slice(-(fpsHistoryLimit - 1));
        fpsSamples.push({time: now, value});
      } else {
        fpsSamples = [];
      }
      refreshFps(now);
    }

    function processMetrics(sample) {
      const time = performance.now();
      const cpu = sample?.cpuPercent;
      const memory = sample?.workingSetBytes;
      const cpuPercent = Number.isFinite(cpu) && cpu >= 0 && cpu <= 100 ? cpu : null;
      const workingSetBytes = Number.isSafeInteger(memory) && memory >= 0 ? memory : null;
      processSample = cpuPercent === null && workingSetBytes === null ? null : {cpuPercent, workingSetBytes, time};
      refreshProcess(time);
    }

    function session(id) {
      const next = typeof id === "string" && id.trim() ? id : null;
      if (next === sessionId) return;
      sessionId = next;
      startedAt = performance.now();
      input(null);
      fps(null);
      processMetrics(null);
      refreshSession(startedAt);
    }

    function bindings(additional = []) {
      const extra = Array.isArray(additional) ? additional.slice(0, 6).map(binding => ({
        label: boundedText(binding?.label, 28),
        key: boundedText(binding?.key, 22),
      })).filter(binding => binding.label && binding.key) : [];
      const rows = [...fixedBindings, ...extra].map(binding => {
        const row = element("div", "rim-player-binding");
        const label = element("span", "rim-player-muted", binding.label);
        const shortcut = element("kbd", "rim-player-shortcut", binding.key);
        label.title = binding.label;
        shortcut.title = binding.key;
        row.append(label, shortcut);
        return row;
      });
      bindingPanel.replaceChildren(...rows);
    }

    bindings();
    return Object.freeze({render, input, fps, processMetrics, session, bindings});
  }

  window.createRIMVISUALSPlayerHud = createRIMVISUALSPlayerHud;
})();
