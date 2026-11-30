(() => {
  "use strict";

  const suffixes = ["hud", "events", "cooldowns", "regions", "notices"];

  function createServerHud(container) {
    const rail = document.createElement("div");
    rail.className = "rim-server-hud";
    rail.hidden = true;
    container.append(rail);
    const panels = new Map();
    let settings = {};
    let snapshot = null;
    let active = false;
    let interval;
    let notice;
    let noticeUntil = 0;
    let lastNotice;

    function panel(key, title, lines) {
      let node = panels.get(key);
      if (!node) {
        node = document.createElement("section");
        node.className = "rim-server-panel";
        const heading = document.createElement("strong");
        const body = document.createElement("div");
        node.append(heading, body);
        rail.append(node);
        panels.set(key,node);
      }
      node.hidden = !lines.length;
      if (node.hidden) return;
      node.firstElementChild.textContent = title;
      const body = node.lastElementChild;
      if (body.dataset.lines === JSON.stringify(lines)) return;
      body.dataset.lines = JSON.stringify(lines);
      body.replaceChildren(...lines.map(text => {
        const line = document.createElement("div");
        line.textContent = text;
        return line;
      }));
    }

    function paint() {
      const server = snapshot?.server;
      const recognized = server === "holyworld" || server === "funtime";
      rail.hidden = !active || !recognized || !settings[`${server}-helper`]?.enabled;
      if (rail.hidden) return;
      const now = Date.now();
      const name = server === "holyworld" ? "HolyWorld" : "FunTime";
      const timers = (snapshot.timers || []).slice(0,4).flatMap(timer => {
        const remaining = Number.isFinite(timer.until) ? Math.ceil((timer.until - now) / 1000) : timer.remaining;
        return remaining > 0 ? [`${timer.label} · ${remaining} с`] : [];
      });
      const values = {
        hud:[snapshot.host, snapshot.event, snapshot.region].filter(Boolean),
        events:snapshot.event ? [snapshot.event] : [],
        cooldowns:timers,
        regions:snapshot.region ? [snapshot.region] : [],
        notices:now < noticeUntil && notice ? [notice] : [],
      };
      const titles = {hud:name, events:"События", cooldowns:"Таймеры", regions:"Регион", notices:"Уведомления"};
      for (const key of suffixes) panel(key,titles[key],settings[`${server}-${key}`]?.enabled ? values[key] : []);
    }

    function render(next, visible) {
      settings = next;
      active = visible;
      clearInterval(interval);
      if (active && snapshot?.server) interval = setInterval(paint,400);
      paint();
    }

    return Object.freeze({
      render,
      update(next) {
        if (next?.server !== snapshot?.server || next?.host !== snapshot?.host) {
          notice = undefined;
          noticeUntil = 0;
          lastNotice = undefined;
        }
        const text = next?.notification?.text;
        if (text && text !== lastNotice) {
          notice = text;
          noticeUntil = Date.now() + 4000;
        }
        lastNotice = text;
        snapshot = next;
        render(settings,active);
      },
    });
  }

  window.createRIMVISUALSServerHud = createServerHud;
})();
