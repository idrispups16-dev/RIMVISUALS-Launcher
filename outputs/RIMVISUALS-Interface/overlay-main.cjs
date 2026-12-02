const { app, BrowserWindow, dialog, ipcMain, screen } = require("electron");
const { execFile, spawn } = require("node:child_process");
const { randomUUID } = require("node:crypto");
const { open, rename, rm, writeFile } = require("node:fs/promises");
const { createInterface } = require("node:readline");
const path = require("node:path");
const { exchange, watchVisualLog } = require("./vanilla-bridge.cjs");
const gameSettings = require("./game-settings.js");
const { autoSelectOnShift, lossReason, supportsWorld } = require("./session-compat.cjs");
const { createTrace } = require("./trace.cjs");
const worldTuning = require("./world-tuning.js");
const { readHurtCamera, writeHurtCamera, readSoundLevels, writeSoundLevels, readNativeMenuKey, writeNativeMenuKey } = require("./game-options.cjs");

const python = process.env.RIMVISUALS_PYTHON;
const demo = process.env.RIMVISUALS_OVERLAY_DEMO === "1";
const attach = process.env.RIMVISUALS_ATTACH === "1";
let loaderWindow;
app.setName("RIMVISUALS Loader Prototype");
const capturePath = process.env.RIMVISUALS_LOADER_SCREENSHOT;
const prototypeState = process.env.RIMVISUALS_PROTOTYPE_STATE;
if (prototypeState) app.setPath("userData",prototypeState);
if (!python) {
  console.error("Run start_loader.py to start RIMVISUALS.");
  app.exit(1);
} else if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on("second-instance", () => {
    if (loaderWindow && !loaderWindow.isDestroyed()) {
      loaderWindow.restore();
      loaderWindow.focus();
    }
  });
  app.whenReady().then(start).catch((error) => {
    console.error(error);
    app.exit(1);
  });
}

async function start() {
  const preload = path.join(__dirname, "overlay-preload.cjs");
  const overlay = new BrowserWindow({
    title: "RIMVISUALS · Minecraft Preview",
    width: 850,
    height: 480,
    show: false,
    frame: false,
    transparent: true,
    backgroundColor: "#00000000",
    focusable: false,
    skipTaskbar: true,
    alwaysOnTop: true,
    resizable: false,
    hasShadow: false,
    webPreferences: {
      preload,
      additionalArguments: ["--rimvisuals-overlay"],
      contextIsolation: true,
      sandbox: true,
      nodeIntegration: false,
      backgroundThrottling: false,
    },
  });
  const loader = demo || attach ? null : new BrowserWindow({
    title: "RIMVISUALS Loader",
    width: 1120,
    height: 690,
    minWidth: 735,
    minHeight: 545,
    backgroundColor: "#0b0c0d",
    titleBarStyle: "hidden",
    titleBarOverlay: { color: "#0d0e10", symbolColor: "#b9bbba", height: 42 },
    show: false,
    webPreferences: {
      preload, contextIsolation: true, sandbox: true, nodeIntegration: false,
      backgroundThrottling: !capturePath,
      offscreen: Boolean(capturePath),
    },
  });
  loaderWindow = loader;
  for (const window of [overlay, loader].filter(Boolean)) {
    window.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
    window.webContents.on("will-navigate", (event) => event.preventDefault());
  }
  overlay.setIgnoreMouseEvents(true);

  const trace = createTrace(path.join(app.getPath("userData"),"rimvisuals-diagnostics.log"));
  let state;
  let opened = false;
  let hidePending;
  let releasePending;
  let demoStarted = false;
  let selected = null;
  let selectedPid = null;
  let openPending = null;
  let sessions = [];
  let lastSelected = null;
  let sessionsScanned = false;
  let bridgeBusy = false;
  let stopVisualLog;
  let visualLinked = false;
  let lastAbsorption;
  let lastAmbience;
  let lastModules;
  let lastWorldModules;
  let lastInventory;
  let lastTarget;
  let lastTuning;
  let playerSession = null;
  let lastGameScope = null;
  let audioBusy = false;
  let serverRules = {};
  let serverKey = null;
  let serverWatch;
  let serverGeneration = 0;
  let zoomConfig = null;
  let zoomSource = null;
  let zoomChild;
  let fpsWanted = false;
  let fpsSource = null;
  let fpsFeed;
  let fpsExpire;
  let performanceWanted = false;
  let performanceSource = null;
  let performanceFeed;
  const defaultGameDir = process.env.RIMVISUALS_GAME_DIR;
  const explicitGameDir = process.env.RIMVISUALS_EXPLICIT_GAME_DIR === "1";
  // The profile folder of the selected game comes from its own command line unless --game-dir was given.
  let detectedDir = null;
  const gameDirNow = () => explicitGameDir ? defaultGameDir : detectedDir || defaultGameDir;
  function detectProfile(game) {
    detectedDir = null;
    execFile(python,[path.join(__dirname,"game_info.py"),String(game.pid)],{windowsHide:true,timeout:4000},(error,out) => {
      let info = null;
      try { info = JSON.parse(out); } catch {}
      if (selected !== game.id || selectedPid !== game.pid) return;
      detectedDir = info?.gameDir ?? null;
      trace("profile", {pid:game.pid, gameDir:detectedDir, version:info?.version ?? null, error:error?.message ?? null});
      syncServerWatch();
    });
  }
  const handle = overlay.getNativeWindowHandle().readBigUInt64LE().toString();

  function syncPlayerSession() {
    const game = sessions.find(candidate => candidate.id === selected);
    const session = game?.profile ? `${game.id}:${game.profile}` : null;
    if (session === playerSession) return;
    playerSession = session;
    overlay.webContents.send("rim-player-session", session);
  }

  function stopZoom() {
    const child = zoomChild;
    zoomChild = undefined;
    zoomSource = null;
    if (!child || child.exitCode !== null) return;
    child.stdin.end();
    const deadline = setTimeout(() => { if (child.exitCode === null) child.kill(); },600);
    deadline.unref();
  }

  function syncZoom() {
    const game = sessions.find(candidate => candidate.id === selected && candidate.version === "1.21.11");
    const next = zoomConfig && game ? `${game.id}:${zoomConfig.key}:${zoomConfig.factor}` : null;
    if (next === zoomSource) return;
    stopZoom();
    if (!next || overlay.isDestroyed()) return;
    zoomSource = next;
    const child = spawn(python, [path.join(__dirname,"game-zoom.py"),game.id,"--key",zoomConfig.key,
      "--factor",String(zoomConfig.factor),"--parent-pid",String(process.pid),"--stop-on-stdin-close"], {
      windowsHide:true, stdio:["pipe","pipe","ignore"],
    });
    zoomChild = child;
    const report = message => {
      if (zoomChild === child && !overlay.isDestroyed()) overlay.webContents.send("rim-zoom-status", message);
    };
    child.stdin.on("error", () => {});
    const lines = createInterface({input:child.stdout});
    lines.once("line", line => {
      try { if (JSON.parse(line).ready === true) report("Приближение готово для выбранного окна."); }
      catch { report("Windows не подтвердила подключение Zoom."); }
    });
    child.on("error", () => report("Не удалось открыть Zoom."));
    child.on("close", () => report("Zoom отключён от окна."));
  }

  function stopServerWatch() {
    serverGeneration++;
    serverWatch?.().catch(() => {});
    serverWatch = undefined;
    serverKey = null;
    if (!overlay.isDestroyed()) overlay.webContents.send("rim-server-state", null);
  }

  function syncServerWatch() {
    const multiplayer = sessions.filter(candidate => candidate.version === "1.21.11" && !candidate.singleplayer && candidate.profile);
    const game = multiplayer.length === 1 && multiplayer[0].id === selected ? multiplayer[0] : null;
    const next = (explicitGameDir || detectedDir) && gameDirNow() && game && Object.values(serverRules).some(rule => rule.enabled)
      ? `${game.id}:${JSON.stringify(serverRules)}` : null;
    if (next === serverKey) return;
    stopServerWatch();
    if (!next || overlay.isDestroyed()) return;
    serverKey = next;
    const generation = serverGeneration;
    const valid = () => serverGeneration === generation && !overlay.isDestroyed();
    const { watchServerLog } = require("./server-log.cjs");
    watchServerLog({path:path.join(gameDirNow(),"logs","latest.log"), rules:serverRules, valid,
      onUpdate: state => { if (valid()) overlay.webContents.send("rim-server-state", state); },
      onError: () => { if (valid()) overlay.webContents.send("rim-server-state", null); },
    }).then(stop => {
      if (valid()) serverWatch = stop;
      else stop().catch(() => {});
    }).catch(() => {
      if (valid()) overlay.webContents.send("rim-server-state", null);
    });
  }

  function openMenu(open, previewMs = 0) {
    clearTimeout(releasePending);
    if (opened === open || overlay.isDestroyed()) return;
    opened = open;
    trace("menu", {open, selected});
    if (demo) return;
    overlay.setIgnoreMouseEvents(!open);
    if (open) {
      overlay.setFocusable(true);
      overlay.focus();
      setTimeout(() => { if (!overlay.isDestroyed()) trace("menu-focus", {overlayFocused:overlay.isFocused()}); }, 150);
    } else {
      const release = () => {
        if (overlay.isDestroyed() || opened) return;
        overlay.setFocusable(false);
        overlay.blur();
        returnToGame();
      };
      if (previewMs > 0) releasePending = setTimeout(release, previewMs);
      else release();
    }
  }

  // Give the keyboard back to the selected Minecraft window after the menu closes.
  function returnToGame() {
    const game = sessions.find(candidate => candidate.id === selected);
    if (!game || demo) return;
    const args = [path.join(__dirname,"game_focus.py"),"focus",game.id,String(game.pid),game.version,
      overlay.getNativeWindowHandle().readBigUInt64LE().toString()];
    execFile(python,args,{windowsHide:true,timeout:1500},error => trace("return-focus", {ok:!error, game:game.id}));
  }

  ipcMain.on("rim-overlay-menu", (event, open, previewMs) => {
    const allowed = event.sender === overlay.webContents && (!open || (!bridgeBusy && state?.active && state.id === selected));
    if (!allowed) {
      trace("menu-refused", {open, fromOverlay:event.sender === overlay.webContents, bridgeBusy,
        active:state?.active ?? null, stateId:state?.id ?? null, selected});
      return;
    }
    openMenu(open, Number.isFinite(previewMs) ? Math.max(0, Math.min(5000, previewMs)) : 0);
  });

  function resetOverlay() {
    clearTimeout(hidePending);
    clearTimeout(releasePending);
    if (overlay.isDestroyed()) return;
    opened = false;
    overlay.setIgnoreMouseEvents(true);
    overlay.setFocusable(false);
    overlay.webContents.send("rim-overlay-reset");
    overlay.hide();
  }

  function fromLoader(event) {
    return loader && !loader.isDestroyed() && event.sender === loader.webContents;
  }

  let optionsBusy = false;
  const optionsWritable = () => sessionsScanned && sessions.length === 0;
  function bindProfileOptions(channel, key, read, write) {
    let selection = null;
    ipcMain.handle(channel, async (event, request) => {
      if (!fromLoader(event)) return {error:"Эта настройка сохраняется из окна RIMVISUALS."};
      if (optionsBusy) return {error:"Дождись завершения текущего действия."};
      if (!optionsWritable()) return {error:"Закрой Minecraft перед изменением файла настроек."};
      optionsBusy = true;
      try {
        if (request?.op === "choose") {
          selection = null;
          const {canceled,filePaths} = await dialog.showOpenDialog(loader, {
            title:"Выбрать файл настроек Minecraft 1.21.11",
            defaultPath:gameDirNow() ? path.join(gameDirNow(),"options.txt") : undefined,
            filters:[{name:"Параметры Minecraft",extensions:["txt"]}], properties:["openFile"],
          });
          if (canceled) return {cancelled:true};
          const file = filePaths[0];
          const result = await read(file);
          selection = {file,token:result.token};
          return {[key]:result[key],profile:result.profile};
        }
        if (request?.op !== "save" || !selection) return {error:"Сначала выбери файл настроек Minecraft."};
        const result = await write(selection.file,selection.token,request[key],optionsWritable);
        selection.token = result.token;
        return {[key]:result[key],profile:result.profile,saved:true};
      } catch (error) {
        return {error:error.code ? "Не удалось прочитать или записать файл настроек Minecraft." : error.message};
      } finally {
        optionsBusy = false;
      }
    });
  }
  bindProfileOptions("rim-hurt-camera", "value", readHurtCamera, writeHurtCamera);
  bindProfileOptions("rim-sound-options", "values", readSoundLevels, writeSoundLevels);
  bindProfileOptions("rim-native-menu-key", "binding", readNativeMenuKey, writeNativeMenuKey);

  let exportingPreset = false;
  ipcMain.handle("rim-resource-preset", async (event, request) => {
    const parent = fromLoader(event) ? loader : event.sender === overlay.webContents && opened ? overlay : null;
    if (!parent) return {ok:false,error:"Открой настройки визуалов в RIMVISUALS."};
    if (exportingPreset) return {ok:false,error:"Ресурс-пак уже сохраняется."};
    const payload = JSON.stringify(request);
    if (!payload || payload.length > 4096 || typeof request?.preset !== "string" || !request.options ||
        typeof request.options !== "object" || Array.isArray(request.options)) {
      return {ok:false,error:"Недопустимые настройки ресурс-пака."};
    }
    exportingPreset = true;
    try {
      const stdout = await new Promise((resolve, reject) => {
        execFile(python, [path.join(__dirname,"resource-presets.py"), payload],
          {windowsHide:true, timeout:10000, maxBuffer:500000}, (error, output) => error ? reject(error) : resolve(output));
      });
      const result = JSON.parse(stdout);
      if (!/^RIMVISUALS-[A-Za-z-]+-Custom-1\.21\.11\.zip$/.test(result.filename) || typeof result.zip !== "string" ||
          result.kind !== (request.preset === "water-fog" ? "datapack" : "resourcepack")) {
        throw new Error("Invalid resource pack output");
      }
      const bytes = Buffer.from(result.zip,"base64");
      if (bytes.length < 22 || bytes.subarray(0,4).toString("hex") !== "504b0304") throw new Error("Invalid ZIP output");
      const datapack = result.kind === "datapack";
      const defaultPath = gameDirNow() ? path.join(gameDirNow(),datapack ? "saves" : "resourcepacks",result.filename) : result.filename;
      const {canceled, filePath} = await dialog.showSaveDialog(parent, {
        title:datapack ? "Сохранить в папку datapacks выбранного мира" : "Сохранить ресурс-пак RIMVISUALS",
        defaultPath, filters:[{name:"Архив ZIP",extensions:["zip"]}],
      });
      if (canceled || !filePath) return {cancelled:true};
      if (path.extname(filePath).toLowerCase() !== ".zip") return {ok:false,error:"Выбери имя файла с расширением .zip."};
      const temporary = path.join(path.dirname(filePath),`.rimvisuals-${randomUUID()}.tmp`);
      const file = await open(temporary,"wx");
      try {
        try {
          await file.writeFile(bytes);
        } finally {
          await file.close();
        }
        await rename(temporary,filePath);
      } finally {
        await rm(temporary,{force:true}).catch(() => {});
      }
      return {ok:true};
    } catch {
      return {ok:false,error:"Не удалось создать или записать ZIP. Проверь доступ к папке и попробуй снова."};
    } finally {
      exportingPreset = false;
      if (state?.id !== selected || !state?.active) {
        hidePending = setTimeout(() => {
          if (!exportingPreset && (!state?.active || state.id !== selected)) resetOverlay();
        },180);
      }
    }
  });

  function resetGameVisuals() {
    stopVisualLog?.();
    stopVisualLog = undefined;
    visualLinked = false;
    lastAbsorption = undefined;
    lastAmbience = undefined;
    lastModules = undefined;
    lastWorldModules = undefined;
    lastInventory = undefined;
    lastTarget = undefined;
    lastTuning = undefined;
    if (!overlay.isDestroyed()) overlay.webContents.send("rim-game-reset");
  }

  function stopFps() {
    clearTimeout(fpsExpire);
    const feed = fpsFeed;
    fpsFeed = undefined;
    fpsSource = null;
    feed?.stdin.end();
    if (!overlay.isDestroyed()) overlay.webContents.send("rim-game-fps", null);
  }

  function syncFps() {
    const id = fpsWanted && sessions.some(game => game.id === selected && game.singleplayer && game.version === "1.21.11")
      ? selected : null;
    if (id === fpsSource) return;
    stopFps();
    if (!id || overlay.isDestroyed()) return;
    fpsSource = id;
    const feed = spawn(python, [path.join(__dirname, "fps_feed.py"), id], {
      windowsHide:true, stdio:["pipe", "pipe", "pipe"],
    });
    fpsFeed = feed;
    feed.stdin.on("error", () => {});
    feed.stderr.setEncoding("utf8");
    feed.stderr.on("data", (message) => console.error(message.trim()));
    feed.on("error", (error) => console.error(error.message));
    createInterface({input:feed.stdout}).on("line", line => {
      if (fpsFeed !== feed || overlay.isDestroyed() || !/^\d{1,5}$/.test(line)) return;
      const fps = Number(line);
      if (!fps) return;
      overlay.webContents.send("rim-game-fps", fps);
      clearTimeout(fpsExpire);
      fpsExpire = setTimeout(() => {
        if (fpsFeed === feed && !overlay.isDestroyed()) overlay.webContents.send("rim-game-fps", null);
      }, 4500);
    });
    feed.on("close", () => {
      if (fpsFeed !== feed) return;
      fpsFeed = undefined;
      clearTimeout(fpsExpire);
      if (!overlay.isDestroyed()) overlay.webContents.send("rim-game-fps", null);
    });
  }

  ipcMain.on("rim-fps-wanted", (event, enabled) => {
    if (event.sender !== overlay.webContents) return;
    fpsWanted = enabled === true;
    syncFps();
  });

  function stopPerformance() {
    const feed = performanceFeed;
    performanceFeed = undefined;
    performanceSource = null;
    feed?.stdin.end();
    if (!overlay.isDestroyed()) overlay.webContents.send("rim-performance-metrics", null);
  }

  function syncPerformance() {
    const game = performanceWanted ? selectedGame() : null;
    const key = game ? `${game.id}:${game.pid}` : null;
    if (key === performanceSource) return;
    stopPerformance();
    if (!game || overlay.isDestroyed()) return;
    performanceSource = key;
    const feed = spawn(python,["-B",path.join(__dirname,"game-performance.py"),game.id],{
      windowsHide:true,stdio:["pipe","pipe","ignore"],
    });
    performanceFeed = feed;
    feed.stdin.on("error",() => {});
    const publish = value => {
      if (performanceFeed === feed && !overlay.isDestroyed()) overlay.webContents.send("rim-performance-metrics",value);
    };
    createInterface({input:feed.stdout}).on("line",line => {
      try { publish(JSON.parse(line)); } catch { /* Ignore incomplete samples. */ }
    });
    feed.on("error",() => publish(null));
    feed.on("close",() => publish(null));
  }

  ipcMain.on("rim-performance-wanted", (event,enabled) => {
    if (event.sender !== overlay.webContents) return;
    performanceWanted = enabled === true;
    syncPerformance();
  });
  ipcMain.on("rim-server-watch", (event, raw) => {
    if (event.sender !== overlay.webContents) return;
    serverRules = Object.fromEntries(["holyworld","funtime"].map(id => {
      const rule = raw?.[id];
      const fields = ["aliases","eventPrefix","timerPrefix","regionPrefix"];
      return [id, {enabled:rule?.enabled === true, notifications:rule?.notifications === true,
        ...Object.fromEntries(fields.map(key => [key, typeof rule?.[key] === "string" ? rule[key].slice(0,160) : ""]))}];
    }));
    syncServerWatch();
  });
  ipcMain.on("rim-zoom-config", (event, value) => {
    if (event.sender !== overlay.webContents) return;
    zoomConfig = value?.enabled === true && typeof value.key === "string" && /^(?:[A-Z0-9]|F(?:[1-9]|1[0-2]))$/.test(value.key) &&
      Number.isFinite(value.factor) && value.factor >= 1.25 && value.factor <= 4 ? {key:value.key,factor:value.factor} : null;
    syncZoom();
  });

  ipcMain.handle("rim-game-audio", async (event, request) => {
    const id = selected;
    const failed = error => ({ok:false,error});
    if (event.sender !== overlay.webContents || !opened || !state?.active || state.id !== id ||
        !sessions.some(game => game.id === id && game.version === "1.21.11")) {
      return failed("Открой ClickGUI в выбранном окне Minecraft 1.21.11.");
    }
    if (audioBusy) return failed("Подожди ответ Windows Audio.");
    const validRead = request?.op === "read" && Object.keys(request).length === 1;
    const validVolume = request?.op === "set" && Object.keys(request).length === 2 &&
      Number.isInteger(request.volume) && request.volume >= 0 && request.volume <= 100;
    const validMute = request?.op === "set" && Object.keys(request).length === 2 && typeof request.muted === "boolean";
    if (!validRead && !validVolume && !validMute) return failed("Недопустимая настройка звука.");
    audioBusy = true;
    try {
      const result = await new Promise((resolve, reject) => {
        execFile(python, [path.join(__dirname, "game-audio.py"), id, JSON.stringify(request)],
          {windowsHide:true, timeout:5000, maxBuffer:8192}, (error, stdout) => {
            if (error) reject(error);
            else resolve(stdout);
          });
      });
      return selected === id ? JSON.parse(result) : failed("Окно Minecraft изменилось.");
    } catch {
      return failed("Не удалось прочитать громкость Minecraft.");
    } finally {
      audioBusy = false;
    }
  });

  ipcMain.handle("rim-loader-list", (event) => fromLoader(event) && sessionsScanned ? sessions : null);
  const selectedGame = () => sessions.find(game => game.id === selected && game.pid === selectedPid);
  function syncGameScope() {
    const game = selectedGame();
    const value = game ? {id:game.id,version:game.version,world:Boolean(gameDirNow() && supportsWorld(game))} : null;
    const key = JSON.stringify(value);
    if (key === lastGameScope || overlay.isDestroyed()) return;
    lastGameScope = key;
    overlay.webContents.send("rim-session-scope",value);
  }
  function chooseGame(game) {
    if (selected !== game.id || selectedPid !== game.pid) resetGameVisuals();
    selected = game.id;
    selectedPid = game.pid;
    detectProfile(game);
    syncGameScope();
    syncPlayerSession();
    syncFps();
    syncPerformance();
    syncServerWatch();
    syncZoom();
    openPending = null;
    return { ...game, connected:true, overlayOnly:true };
  }
  const proveWindow = (mode, game) => new Promise(resolve => {
    const args = [path.join(__dirname,"game_focus.py"),mode,game.id,String(game.pid),game.version];
    if (mode === "focus") args.push(loader.getNativeWindowHandle().readBigUInt64LE().toString());
    execFile(python,args,{windowsHide:true,timeout:1500},error => resolve(!error));
  });
  ipcMain.handle("rim-loader-connect", async (event, id) => {
    if (!fromLoader(event)) return null;
    const game = sessions.find((candidate) => candidate.id === id);
    if (!game || !await proveWindow("check",game) || !fromLoader(event) ||
        !sessions.some(candidate => candidate.id === game.id && candidate.pid === game.pid)) return null;
    return chooseGame(game);
  });
  async function focusSelected(event,id) {
    const game = selectedGame();
    if (!fromLoader(event) || !game || id !== selected) return {error:"Выбранное окно Minecraft недоступно."};
    if (!await proveWindow("focus",game) || selectedGame()?.pid !== game.pid || selected !== game.id) {
      return {error:"Windows не переключил окно. Открой Minecraft через панель задач и нажми правый Shift."};
    }
    return {ok:true};
  }
  ipcMain.handle("rim-loader-return", (event, id) => focusSelected(event,id));
  ipcMain.handle("rim-loader-disconnect", (event) => {
    if (!fromLoader(event)) return;
    selected = null;
    selectedPid = null;
    syncGameScope();
    syncPlayerSession();
    syncFps();
    syncPerformance();
    syncServerWatch();
    syncZoom();
    resetGameVisuals();
    openPending = null;
    resetOverlay();
  });

  function enterCommand(id, value) {
    return new Promise((resolve, reject) => {
      const child = spawn(python, [path.join(__dirname, "game_input.py"), id, String(value), gameDirNow()], {
        windowsHide:true, stdio:["ignore", "ignore", "pipe"], timeout:3000,
      });
      let details = "";
      child.stderr.setEncoding("utf8");
      child.stderr.on("data", (chunk) => { details = (details + chunk).slice(-1000); });
      child.on("error", reject);
      child.on("close", (code) => code === 0 ? resolve() : reject(new Error(details.trim() || "Не удалось передать команду Minecraft.")));
    });
  }

  ipcMain.handle("rim-game-settings", async (event, value) => {
    const game = sessions.find(candidate => candidate.id === selected);
    if (event.sender !== overlay.webContents || !opened || bridgeBusy || !gameDirNow() || !supportsWorld(game) || !state?.active || state.id !== selected) {
      return {error:"Открой ClickGUI в выбранном одиночном мире Minecraft 1.21.11."};
    }
    if (!Number.isInteger(value) || value < 0 || (value >= gameSettings.ambienceBase && !gameSettings.ambienceChange(value) &&
        !gameSettings.moduleChange(value) && !worldTuning.change(value))) {
      return {error:"Недопустимые параметры игры."};
    }
    bridgeBusy = true;
    const id = selected;
    const pid = selectedPid;
    let inputStarted = false;
    const logPath = path.join(gameDirNow(),"logs","latest.log");
    const valid = () => selected === id && selectedGame()?.pid === pid && selectedGame()?.singleplayer && !overlay.isDestroyed();
    try {
      if (!stopVisualLog) {
        const stop = await watchVisualLog(logPath, visual => {
          if (!valid()) return;
          if (visual.type === "absorption") lastAbsorption = visual;
          if (visual.type === "ambience") lastAmbience = visual;
          if (visual.type === "modules") {
            if (visual.value >= gameSettings.worldModuleBase) lastWorldModules = visual;
            else lastModules = visual;
          }
          if (visual.type === "inventory") lastInventory = visual;
          if (visual.type === "target") lastTarget = visual;
          if (visual.type === "tuning") lastTuning = visual;
          const snapshot = ["absorption", "ambience", "modules", "inventory", "target", "tuning"].includes(visual.type);
          if (visualLinked && (snapshot || (state?.active && state.id === id))) {
            overlay.webContents.send("rim-game-visual", visual);
          }
        }, error => {
          if (valid()) resetGameVisuals();
          console.error(error.message);
        });
        if (!valid()) {
          await stop();
          throw new Error("Выбранный мир больше недоступен.");
        }
        stopVisualLog = stop;
      }
      const updated = await exchange({
        path:logPath, payload:value, valid,
        submit:async command => {
          inputStarted = true;
          const input = enterCommand(id,command);
          overlay.webContents.send("rim-overlay-command-close");
          openMenu(false);
          await input;
        },
      });
      if (!valid() || !stopVisualLog) throw new Error("Связь с миром потеряна.");
      if (!visualLinked) {
        if (lastAbsorption) overlay.webContents.send("rim-game-visual", lastAbsorption);
        if (lastAmbience) overlay.webContents.send("rim-game-visual", lastAmbience);
        if (lastModules) overlay.webContents.send("rim-game-visual", lastModules);
        if (lastWorldModules) overlay.webContents.send("rim-game-visual", lastWorldModules);
        if (lastInventory) overlay.webContents.send("rim-game-visual", lastInventory);
        if (lastTarget) overlay.webContents.send("rim-game-visual", lastTarget);
        if (lastTuning) overlay.webContents.send("rim-game-visual", lastTuning);
      }
      visualLinked = true;
      return {value:updated};
    } catch (error) {
      if (!visualLinked && valid()) resetGameVisuals();
      return {error:error.code === "ENOENT" ? "Журнал выбранного профиля Minecraft недоступен." : error.message};
    } finally {
      bridgeBusy = false;
      if (valid() && state?.active && state.id === id) {
        overlay.showInactive();
        openMenu(true);
        overlay.webContents.send("rim-overlay-open");
      } else if (valid() && inputStarted) {
        openPending = {id,until:Date.now() + 900};
      }
    }
  });

  await overlay.loadFile(path.join(__dirname, "index.html"));
  const watcher = spawn(python, [path.join(__dirname, "window_watch.py"), handle], {
    windowsHide: true,
    stdio: ["ignore", "pipe", "inherit"],
  });
  const lines = createInterface({ input: watcher.stdout });
  lines.on("line", (line) => {
    const next = JSON.parse(line);
    if (overlay.isDestroyed()) return;
    const old = state;
    state = next;
    if (!sessionsScanned || JSON.stringify(sessions) !== JSON.stringify(next.sessions)) {
      if (sessions.some(game => game.id === selected && game.singleplayer) && !next.sessions.some(game => game.id === selected && game.singleplayer)) {
        resetGameVisuals();
      }
      sessions = next.sessions;
      sessionsScanned = true;
      if (loader && !loader.isDestroyed()) loader.webContents.send("rim-loader-sessions", sessions);
      if (selected && !selectedGame()) {
        const reason = lossReason(lastSelected, sessions);
        console.log(`RIMVISUALS: link lost — ${reason}`);
        selected = null;
        selectedPid = null;
        openPending = null;
        resetOverlay();
        if (loader && !loader.isDestroyed()) loader.webContents.send("rim-loader-lost",reason);
      }
    }
    lastSelected = sessions.find(game => game.id === selected) ?? lastSelected;
    if (demo && next.active) {
      selected = next.id;
      selectedPid = sessions.find(game => game.id === next.id)?.pid ?? null;
    }
    if (attach && !selected && next.active && sessions.some(game => game.id === next.id)) {
      selected = next.id;
      selectedPid = sessions.find(game => game.id === next.id)?.pid ?? null;
      resetGameVisuals();
      console.log(`RIMVISUALS: attached to Minecraft ${sessions.find(game => game.id === next.id)?.version}`);
    }
    if (next.shift && next.shift.n !== old?.shift?.n) {
      trace("shift", {...next.shift, selected, sessions:sessions.length, opened});
    }
    const foregroundGame = !demo && autoSelectOnShift(next,old,sessions,selected);
    if (foregroundGame) {
      trace("auto-select", {id:foregroundGame.id, version:foregroundGame.version, pid:foregroundGame.pid});
      const session = chooseGame(foregroundGame);
      if (loader && !loader.isDestroyed()) loader.webContents.send("rim-loader-auto-connect",session);
    }
    syncGameScope();
    syncPlayerSession();
    syncFps();
    syncPerformance();
    syncServerWatch();
    syncZoom();
    if (next.active && next.id === selected && next.playing) {
      const [down,left,right] = next.playing;
      const previous = old?.id === next.id && old.playing ? old.playing : next.playing;
      overlay.webContents.send("rim-player-input", {
        down, clicks:{left:Math.max(0,left-previous[1]),right:Math.max(0,right-previous[2])},
      });
    } else if (old?.playing) {
      overlay.webContents.send("rim-player-input", null);
    }
    if (next.toggle !== (old?.toggle ?? 0) && (!next.active || next.id !== selected)) {
      trace("toggle-dropped", {active:next.active, id:next.id, selected});
    }
    if (!next.active || next.id !== selected) {
      if (old?.active) hidePending = setTimeout(() => {
        if (exportingPreset || state.active && state.id === selected) return;
        resetOverlay();
      }, 180);
      return;
    }
    clearTimeout(hidePending);
    if (!overlay.isVisible() || JSON.stringify(next.bounds) !== JSON.stringify(old?.bounds)) {
      const winBounds = screen.screenToDipRect(overlay, next.bounds);
      overlay.setBounds(winBounds);
    }
    if (!overlay.isVisible()) overlay.showInactive();
    if (openPending) {
      if (openPending.id === selected && openPending.until >= Date.now()) overlay.webContents.send("rim-overlay-open");
      openPending = null;
    }
    if (demo && !demoStarted) {
      demoStarted = true;
      overlay.webContents.send("rim-overlay-demo");
      setTimeout(() => app.quit(), 7700);
    }
    if (next.toggle !== (old?.toggle ?? 0)) {
      trace(bridgeBusy ? "toggle-skipped" : "toggle-sent", {bridgeBusy, opened, selected, visible:overlay.isVisible()});
    }
    if (!bridgeBusy && next.toggle !== (old?.toggle ?? 0)) {
      console.log(opened ? "RIMVISUALS: closing ClickGUI" : "RIMVISUALS: opening ClickGUI");
      overlay.webContents.send("rim-overlay-toggle");
    }
  });
  watcher.on("error", (error) => {
    console.error(error);
    app.exit(1);
  });
  watcher.on("exit", () => app.quit());
  overlay.on("closed", () => {
    stopFps();
    stopPerformance();
    stopServerWatch();
    stopZoom();
    stopVisualLog?.();
    watcher.kill();
    app.quit();
  });
  if (loader) {
    loader.on("closed", () => app.quit());
    await loader.loadFile(path.join(__dirname, "index.html"));
    if (capturePath) {
      const paint = await loader.webContents.executeJavaScript(`new Promise(resolve => {
        const started = performance.now();
        const ready = () => {
          const session = document.getElementById("session");
          const loaded = document.body.classList.contains("native-loader") && document.getElementById("character").width === 960;
          const stable = Number(getComputedStyle(document.getElementById("loader-controls")).opacity) > .99;
          if ((loaded && stable && session.dataset.state !== "checking") || performance.now() - started > 4000) {
            requestAnimationFrame(() => requestAnimationFrame(() => resolve({loaded,stable,state:session.dataset.state})));
          } else {
            setTimeout(ready,35);
          }
        };
        ready();
      })`);
      if (!paint.loaded || !paint.stable) throw new Error("Loader renderer did not finish: " + JSON.stringify(paint));
      const picture = await loader.webContents.capturePage();
      if (picture.isEmpty()) throw new Error("Loader screenshot is empty");
      await writeFile(capturePath,picture.toPNG());
      app.quit();
    } else {
      loader.show();
    }
  }
  app.once("before-quit", () => {
    stopFps();
    stopPerformance();
    stopServerWatch();
    stopZoom();
    watcher.kill();
  });
  console.log("RIMVISUALS: waiting for a Minecraft Java window");
}
