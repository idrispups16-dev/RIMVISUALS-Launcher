// Version-family rules. Window connection (overlay) is independent of effect support.
const FAMILIES = [
  {id:"1.21.11", test:(major,minor,patch) => major === 1 && minor === 21 && patch === 11,
    world:true, pack:true},
  {id:"1.21.4", test:(major,minor,patch) => major === 1 && minor === 21 && patch === 4,
    world:false, pack:false,
    reason:"Для этого эффекта нужен мир Minecraft 1.21.11."},
];

function parts(version) {
  const match = /^(\d+)\.(\d+)(?:\.(\d+))?/.exec(String(version ?? ""));
  return match ? [Number(match[1]), Number(match[2]), Number(match[3] ?? 0)] : null;
}

function family(version) {
  const numbers = parts(version);
  return numbers ? FAMILIES.find(item => item.test(...numbers)) ?? null : null;
}

// Any Minecraft Java window can be connected; effects need a supported family.
function compatibility(session) {
  if (!session) return {overlay:false, world:false, reason:"Окно Minecraft не выбрано."};
  const known = family(session.version);
  if (!known) {
    return {overlay:true, world:false, family:null,
      reason:`Пакет эффектов для Minecraft ${session.version} не собран. Работает интерфейс поверх окна.`};
  }
  if (!known.world) return {overlay:true, world:false, family:known.id, reason:known.reason};
  if (session.singleplayer !== true) {
    return {overlay:true, world:false, family:known.id,
      reason:"Игровые эффекты доступны в одиночном мире."};
  }
  return {overlay:true, world:true, family:known.id, reason:""};
}

function supportsWorld(session) {
  return compatibility(session).world;
}

function autoSelectOnShift(next, previous, sessions, selected) {
  if (selected || !next?.active || !next.playing || next.toggle === (previous?.toggle ?? 0)) return;
  return sessions.find(game => game.id === next.id);
}

// Why a selected game is gone, for diagnostics.
function lossReason(previous, sessions) {
  if (!previous) return "Окно не выбрано.";
  const same = sessions.find(game => game.id === previous.id);
  if (same && same.pid !== previous.pid) return "Minecraft перезапущен: окно создано новым процессом.";
  if (same) return "";
  const other = sessions.find(game => game.pid !== previous.pid && game.id !== previous.id);
  return other
    ? "Окно Minecraft закрыто, найден другой запуск. Выбери его заново или нажми правый Shift."
    : "Окно Minecraft закрыто или процесс завершился.";
}

module.exports = {FAMILIES, autoSelectOnShift, compatibility, family, lossReason, supportsWorld};
