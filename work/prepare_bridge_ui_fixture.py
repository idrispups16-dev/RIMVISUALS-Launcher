from pathlib import Path

source = Path('outputs/RIMVISUALS-Interface/index.html').read_text(encoding='utf-8')
stub = '''<base href="../outputs/RIMVISUALS-Interface/">
<script>
window.bridgeTest={state:9536,ambience:0,modules:0,worldModules:199687,calls:[],audio:{ok:true,volume:52,muted:false}};
window.rimvisualsHost={
  overlayPreview:true,
  onToggle(callback) { bridgeTest.toggle=callback; },
  onGameReset(callback) { bridgeTest.reset=callback; },
  onGameVisual(callback) { bridgeTest.visual=callback; },
  onFps(callback) { bridgeTest.fps=callback; },
  onPlayerInput(callback) { bridgeTest.playerInput=callback; },
  onPlayerSession(callback) { bridgeTest.playerSession=callback; },
  onServerState(callback) { bridgeTest.serverState=callback; },
  serverRulesChanged(settings) { bridgeTest.serverRules=settings; },
  onZoomStatus(callback) { bridgeTest.zoomStatus=callback; },
  zoomChanged(settings) { bridgeTest.zoom=settings; },
  async exportResourcePreset(request) {
    bridgeTest.preset=request;
    return bridgeTest.presetResult ?? {ok:true};
  },
  fpsChanged(enabled) { bridgeTest.fpsWanted=enabled; },
  onOpen() {}, onReset() {}, onCommandClose() {}, onDemo() {}, menuChanged() {},
  async gameAudio(request) {
    for (const key of ['volume','muted']) if (key in request) bridgeTest.audio[key]=request[key];
    return {...bridgeTest.audio};
  },
  async gameSettings(value) {
    bridgeTest.calls.push(value);
    await new Promise(resolve=>setTimeout(resolve,55));
    if (bridgeTest.rejectNext) { bridgeTest.rejectNext=false; return {error:"Нет подтверждения"}; }
    if (value >= 40968 && value <= 40973) {
      const bit = 1 << ((value - 40968) >> 1);
      bridgeTest.ambience = value & 1 ? bridgeTest.ambience | bit : bridgeTest.ambience & ~bit;
      return {value:40960+bridgeTest.ambience};
    }
    if (value >= 41000 && value <= 41027) {
      const bit = 1 << ((value - 41000) >> 1);
      bridgeTest.modules = value & 1 ? bridgeTest.modules | bit : bridgeTest.modules & ~bit;
      return {value:49152+bridgeTest.modules};
    }
    if (value >= 41100 && value <= 41145) {
      const bit = 1 << ((value - 41100) >> 1);
      bridgeTest.worldModules = value & 1 ? bridgeTest.worldModules | bit : bridgeTest.worldModules & ~bit;
      return {value:65536+bridgeTest.worldModules};
    }
    const tune = window.rimWorldTuning.change(value);
    if (tune) {
      bridgeTest.tuning[tune.key]=tune.code;
      return {value};
    }
    if (!value) {
      bridgeTest.tuning ??= Object.fromEntries(window.rimWorldTuning.schema.map(spec => [spec.key,spec.defaultCode]));
      bridgeTest.visual({type:"ambience",value:40960+bridgeTest.ambience});
      bridgeTest.visual({type:"modules",value:49152+bridgeTest.modules});
      bridgeTest.visual({type:"modules",value:65536+bridgeTest.worldModules});
      bridgeTest.visual({type:"tuning",values:{...bridgeTest.tuning}});
    }
    if (value) bridgeTest.state=value;
    return {value:bridgeTest.state};
  }
};
</script>'''
Path('work/bridge-ui-app.html').write_text(source.replace('<head>', '<head>\n' + stub, 1), encoding='utf-8')

loader_stub = '''<base href="../outputs/RIMVISUALS-Interface/">
<script>
window.loaderTest={connected:null};
window.rimvisualsHost={
  nativeLoader:true, listSessions:async () => null,
  async nativeMenuKey(request) {
    loaderTest.nativeKey=request;
    return {binding:{rightShift:request.op === "choose"},profile:"TestProfile"};
  },
  async exportResourcePreset(request) { loaderTest.preset=request; return {ok:true}; },
  async hurtCamera(request) {
    loaderTest.camera=request;
    return request.op === "choose" ? {value:100, profile:"TestProfile"} : {value:request.value, profile:"TestProfile", saved:true};
  },
  async soundOptions(request) {
    loaderTest.sound=request;
    loaderTest.soundValues={music:70,weather:40,ui:90,...request.values};
    return {values:loaderTest.soundValues,profile:"TestProfile",saved:request.op === "save"};
  },
  onSessions(callback) { loaderTest.sessions=callback; },
  onDisconnect(callback) { loaderTest.lost=callback; },
  async connect(id) {
    await new Promise(resolve=>setTimeout(resolve,60));
    loaderTest.connected=id;
    return {id,version:"1.21.11",connected:true,overlayOnly:true};
  },
  disconnect:async () => {}, showGameMenu:async () => {}
};
</script>'''
Path('work/bridge-loader-app.html').write_text(source.replace('<head>', '<head>\n' + loader_stub, 1), encoding='utf-8')
