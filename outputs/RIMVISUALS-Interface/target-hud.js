(() => {
  "use strict";

  const targetId = /^(?:unknown|minecraft:[a-z0-9_]{1,48})$/;
  const decimal = new Intl.NumberFormat("ru", {maximumFractionDigits: 1});

  function element(tag, className) {
    const node = document.createElement(tag);
    node.className = className;
    return node;
  }

  function displayName(id) {
    if (id === "unknown") return "Существо";
    const name = id.slice("minecraft:".length).replaceAll("_", " ");
    return name[0].toUpperCase() + name.slice(1);
  }

  function isTarget(value) {
    return value && typeof value.id === "string" && targetId.test(value.id) && value.id !== "minecraft:player" &&
      Number.isFinite(value.health) && value.health >= 0 && value.health <= 1024 &&
      Number.isFinite(value.maxHealth) && value.maxHealth > 0 && value.maxHealth <= 1024 &&
      Number.isFinite(value.distance) && value.distance >= 0 && value.distance <= 5 &&
      [value.x, value.y, value.z].every(axis => Number.isInteger(axis) && Math.abs(axis) <= 30_000_000);
  }

  function createRIMVISUALSTargetHud(container) {
    const panel = element("section", "rim-target-hud");
    panel.hidden = true;
    panel.setAttribute("aria-label", "Цель под прицелом");
    const header = element("div", "rim-target-header");
    const name = element("strong", "rim-target-name");
    const health = element("span", "rim-target-health");
    header.append(name, health);
    const meter = element("div", "rim-target-meter");
    meter.setAttribute("role", "meter");
    meter.setAttribute("aria-label", "Здоровье цели");
    meter.setAttribute("aria-valuemin", "0");
    const fill = element("span", "rim-target-fill");
    meter.append(fill);
    const footer = element("div", "rim-target-footer");
    const distance = element("span", "rim-target-distance");
    const coords = element("span", "rim-target-coords");
    footer.append(distance, coords);
    panel.append(header, meter, footer);
    container.append(panel);

    let snapshot = null;
    let enabled = false;
    let visible = true;

    function draw() {
      panel.hidden = !enabled || !visible || snapshot === null;
      name.textContent = snapshot ? displayName(snapshot.id) : "";
      health.textContent = snapshot ? `${decimal.format(snapshot.health)} / ${decimal.format(snapshot.maxHealth)} HP` : "";
      distance.textContent = snapshot ? `${decimal.format(snapshot.distance)} м` : "";
      coords.textContent = snapshot ? `XYZ ${snapshot.x} / ${snapshot.y} / ${snapshot.z}` : "";
      const fraction = snapshot ? Math.min(1, snapshot.health / snapshot.maxHealth) : 0;
      fill.style.width = `${fraction * 100}%`;
      meter.setAttribute("aria-valuemax", String(snapshot?.maxHealth || 1));
      meter.setAttribute("aria-valuenow", String(snapshot ? Math.min(snapshot.health, snapshot.maxHealth) : 0));
    }

    function reset() {
      snapshot = null;
      draw();
    }

    return {
      enable(value) {
        const next = value === true;
        if (enabled === next) return;
        enabled = next;
        if (!enabled) reset();
        else draw();
      },
      visible(value) {
        const next = value === true;
        if (visible === next) return;
        visible = next;
        draw();
      },
      update(value) {
        if (value === null) {
          reset();
          return true;
        }
        if (!isTarget(value)) return false;
        const {id, health, maxHealth, distance, x, y, z} = value;
        snapshot = {id, health, maxHealth, distance, x, y, z};
        draw();
        return true;
      },
      reset,
    };
  }

  window.createRIMVISUALSTargetHud = createRIMVISUALSTargetHud;
})();
