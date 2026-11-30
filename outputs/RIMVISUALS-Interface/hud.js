(() => {
  "use strict";

  const examples = {
    target: {name:"Манекен", health:14, max:20},
    potions: [{name:"Скорость", time:"0:42"}, {name:"Спешка", time:"1:18"}],
    armor: [{name:"Шлем", durability:84}, {name:"Нагрудник", durability:71}, {name:"Поножи", durability:89}, {name:"Ботинки", durability:96}],
  };

  const container = document.getElementById("hud");
  const panels = new Map();
  const clock = new Intl.DateTimeFormat("ru", {hour:"2-digit", minute:"2-digit"});
  let data = {};
  let absorption = 0;
  let fps = null;
  let refreshClock;
  let clockId;

  function cleanText(value, limit) {
    return typeof value === "string" ? value.trim().slice(0, limit) : "";
  }

  function percent(value) {
    return Number.isFinite(value) ? Math.max(0, Math.min(100, value)) : 0;
  }

  function panel(id, classes) {
    if (!panels.has(id)) {
      const widget = document.createElement("div");
      widget.className = `hud-widget ${classes}`;
      container.append(widget);
      panels.set(id, widget);
    }
    return panels.get(id);
  }

  function line(left, right, className = "") {
    const row = document.createElement("div");
    row.className = `hud-line ${className}`;
    const label = document.createElement("span");
    const value = document.createElement("strong");
    label.textContent = left;
    value.textContent = right;
    row.append(label,value);
    return row;
  }

  function meter(value) {
    const track = document.createElement("div");
    track.className = "hud-meter";
    const bar = document.createElement("span");
    bar.style.width = `${percent(value)}%`;
    track.append(bar);
    return track;
  }

  function visibility(widget, settings, visible) {
    widget.hidden = !(settings?.enabled && visible);
    if (!widget.hidden) {
      widget.style.setProperty("--hud-size", settings.size);
      widget.style.opacity = settings.opacity;
      if (settings.color) widget.style.setProperty("--hud-color", settings.color);
    }
  }

  function atmosphere(settings, budget) {
    const glow = panel("pulse-glow", "hud-edge-glow");
    visibility(glow, settings["pulse-glow"], true);
    const goldenSettings = settings["golden-apple-glow"];
    const golden = panel("golden-apple-glow", "hud-edge-glow hud-golden-glow");
    visibility(golden, goldenSettings, true);
    if (!golden.hidden) golden.style.opacity = absorption > 0
      ? goldenSettings.opacity * Math.min(1, .35 + absorption / 16)
      : 0;
    const particles = panel("particles", "hud-drifting-particles");
    visibility(particles, settings.particles, true);
    if (particles.hidden) return;
    particles.style.setProperty("--drift-pace", settings.particles.duration);
    while (particles.childElementCount > budget) particles.lastElementChild.remove();
    const start = particles.childElementCount;
    const points = Array.from({length:budget - start}, (_, offset) => {
      const index = start + offset;
      const dot = document.createElement("i");
      dot.style.setProperty("--x", `${(index * 53 + 9) % 97 + 1}%`);
      dot.style.setProperty("--y", `${(index * 29 + 13) % 96 + 2}%`);
      dot.style.setProperty("--dx", `${index % 2 ? -19 : 21}px`);
      dot.style.setProperty("--span", `${5 + (index * 7 % 9) / 2}s`);
      dot.style.setProperty("--delay", `${-(index * 13 % 77) / 9}s`);
      dot.style.setProperty("--dot-size", `${1 + index % 3}px`);
      return dot;
    });
    particles.append(...points);
  }

  function reticle(settings) {
    const crosshair = panel("crosshair", "hud-crosshair");
    visibility(crosshair, settings, true);
    if (crosshair.hidden) return;
    if (!crosshair.childElementCount) {
      for (const part of ["left","right","top","bottom","center"]) {
        const stroke = document.createElement("span");
        stroke.dataset.stroke = part;
        crosshair.append(stroke);
      }
    }
    crosshair.style.color = settings.color;
    crosshair.style.setProperty("--reticle-length", `${settings.length}px`);
    crosshair.style.setProperty("--reticle-gap", `${settings.gap}px`);
    crosshair.style.setProperty("--reticle-thickness", `${settings.thickness}px`);
    crosshair.querySelector('[data-stroke="center"]').hidden = !settings.dot;
  }

  function render(settings, demo, active, budget = 24) {
    clearInterval(clockId);
    refreshClock = undefined;
    container.hidden = !active;
    if (!active) return;
    atmosphere(settings, budget);
    const sample = demo ? examples : data;
    const watermark = panel("watermark", "hud-watermark");
    watermark.textContent = "RIMVISUALS";
    visibility(watermark, settings.watermark, true);
    const time = panel("clock", "hud-clock");
    visibility(time, settings["info-hud"], true);
    if (!time.hidden) {
      refreshClock = () => {
        const localTime = clock.format(new Date());
        time.textContent = fps === null || demo ? localTime : `${fps} FPS · ${localTime}`;
      };
      refreshClock();
      clockId = setInterval(refreshClock, 5000);
    }
    reticle(settings.reticle);
    const target = panel("target", "hud-target");
    const focus = sample.target;
    visibility(target, settings["target-hud"], Boolean(focus));
    if (focus) target.replaceChildren(
      line(focus.name, `${focus.health}`),
      meter(focus.health / focus.max * 100),
    );
    const potions = panel("potions", "hud-potions");
    visibility(potions, settings["potion-hud"], Boolean(sample.potions?.length));
    if (sample.potions) potions.replaceChildren(...sample.potions.map(effect => line(effect.name, effect.time)));
    const armor = panel("armor", "hud-armor");
    visibility(armor, settings["armor-hud"], Boolean(sample.armor?.length));
    if (sample.armor) armor.replaceChildren(...sample.armor.map(piece => line(piece.name,`${Math.round(piece.durability)}%`)));
  }

  function update(next) {
    const name = cleanText(next?.target?.name, 24);
    const max = next?.target?.max;
    const health = next?.target?.health;
    data = {
      target: name && Number.isFinite(max) && max > 0 && Number.isFinite(health)
        ? {name,max,health:Math.round(Math.max(0, Math.min(max, health)) * 10) / 10}
        : null,
      potions: Array.isArray(next?.potions)
        ? next.potions.slice(0, 8).map(item => ({name:cleanText(item?.name, 24),time:cleanText(item?.time, 8)})).filter(item => item.name)
        : [],
      armor: Array.isArray(next?.armor)
        ? next.armor.slice(0, 4).map(item => ({name:cleanText(item?.name, 20),durability:percent(item?.durability)})).filter(item => item.name)
        : [],
    };
  }

  function setAbsorption(amount) {
    absorption = Number.isFinite(amount) ? Math.max(0, amount) : 0;
  }

  function setFps(value) {
    fps = Number.isInteger(value) && value > 0 ? value : null;
    refreshClock?.();
  }

  window.rimHud = Object.freeze({render, update, setAbsorption, setFps});
})();
