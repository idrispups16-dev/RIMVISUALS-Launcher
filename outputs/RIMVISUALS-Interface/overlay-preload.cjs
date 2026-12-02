const { contextBridge, ipcRenderer } = require("electron");

const overlay = process.argv.includes("--rimvisuals-overlay");
contextBridge.exposeInMainWorld("rimvisualsHost", overlay ? {
  overlayPreview: true,
  onToggle(callback) {
    ipcRenderer.on("rim-overlay-toggle", () => callback());
  },
  onOpen(callback) {
    ipcRenderer.on("rim-overlay-open", () => callback());
  },
  onReset(callback) {
    ipcRenderer.on("rim-overlay-reset", () => callback());
  },
  onCommandClose(callback) {
    ipcRenderer.on("rim-overlay-command-close", () => callback());
  },
  onSessionScope(callback) {
    ipcRenderer.on("rim-session-scope", (_event, scope) => callback(scope));
  },
  onGameReset(callback) {
    ipcRenderer.on("rim-game-reset", () => callback());
  },
  onGameVisual(callback) {
    ipcRenderer.on("rim-game-visual", (_event, visual) => callback(visual));
  },
  onFps(callback) {
    ipcRenderer.on("rim-game-fps", (_event, fps) => callback(fps));
  },
  onPerformanceMetrics(callback) {
    ipcRenderer.on("rim-performance-metrics", (_event, metrics) => callback(metrics));
  },
  performanceChanged(enabled) {
    ipcRenderer.send("rim-performance-wanted",enabled === true);
  },
  onPlayerSession(callback) {
    ipcRenderer.on("rim-player-session", (_event, id) => callback(id));
  },
  onPlayerInput(callback) {
    ipcRenderer.on("rim-player-input", (_event, input) => callback(input));
  },
  fpsChanged(enabled) {
    ipcRenderer.send("rim-fps-wanted", enabled === true);
  },
  gameSettings: (value) => ipcRenderer.invoke("rim-game-settings", value),
  exportResourcePreset: (request) => ipcRenderer.invoke("rim-resource-preset", request),
  gameAudio: (request) => ipcRenderer.invoke("rim-game-audio", request),
  onServerState(callback) {
    ipcRenderer.on("rim-server-state", (_event, state) => callback(state));
  },
  onZoomStatus(callback) {
    ipcRenderer.on("rim-zoom-status", (_event, status) => callback(status));
  },
  zoomChanged(settings) {
    ipcRenderer.send("rim-zoom-config", settings);
  },
  serverRulesChanged(rules) {
    ipcRenderer.send("rim-server-watch", rules);
  },
  onDemo(callback) {
    ipcRenderer.once("rim-overlay-demo", () => callback());
  },
  menuChanged(open, previewMs) {
    ipcRenderer.send("rim-overlay-menu", open === true, Number(previewMs));
  },
} : {
  nativeLoader: true,
  hurtCamera: (request) => ipcRenderer.invoke("rim-hurt-camera", request),
  soundOptions: (request) => ipcRenderer.invoke("rim-sound-options", request),
  nativeMenuKey: (request) => ipcRenderer.invoke("rim-native-menu-key",request),
  exportResourcePreset: (request) => ipcRenderer.invoke("rim-resource-preset", request),
  listSessions: () => ipcRenderer.invoke("rim-loader-list"),
  connect: (id) => ipcRenderer.invoke("rim-loader-connect", id),
  disconnect: () => ipcRenderer.invoke("rim-loader-disconnect"),
  focusGame: (id) => ipcRenderer.invoke("rim-loader-return", id),
  onAutoConnect(callback) {
    ipcRenderer.on("rim-loader-auto-connect", (_event, session) => callback(session));
  },
  onSessions(callback) {
    ipcRenderer.on("rim-loader-sessions", (_event, sessions) => callback(sessions));
  },
  onDisconnect(callback) {
    ipcRenderer.on("rim-loader-lost", (_event, reason) => callback(reason));
  },
});
