(() => {
  "use strict";

  const itemId = /^minecraft:[a-z0-9_]{1,48}$/;
  const slotCount = 36;
  const hotbarCount = 9;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function createRIMVISUALSInventoryHud(container) {
    const panel = element("section", "rim-inventory-hud");
    panel.setAttribute("aria-label", "Инвентарь Minecraft");
    panel.hidden = true;
    const header = element("div", "rim-inventory-header");
    const occupancy = element("span", "rim-inventory-occupancy");
    header.append(element("strong", "rim-inventory-heading", "Инвентарь"), occupancy);
    const main = element("div", "rim-inventory-grid");
    main.setAttribute("aria-label", "Основной инвентарь");
    const hotbar = element("div", "rim-inventory-grid rim-inventory-hotbar");
    hotbar.setAttribute("aria-label", "Панель быстрого доступа");
    hotbar.hidden = true;
    const cells = Array.from({length: slotCount}, (_, slot) => {
      const cell = element("div", "rim-inventory-cell");
      const label = element("span", "rim-inventory-label");
      const count = element("span", "rim-inventory-count");
      cell.dataset.slot = String(slot);
      cell.append(label, count);
      (slot < hotbarCount ? hotbar : main).append(cell);
      return {cell, label, count, id: "", quantity: 0};
    });
    panel.append(header, main, hotbar);
    container.append(panel);

    let enabled = false;
    let visible = true;
    let showHotbar = false;
    let snapshot = null;

    function paintCell(cell, item, slot) {
      const id = item?.id || "";
      const quantity = item?.count || 0;
      if (cell.id === id && cell.quantity === quantity && cell.cell.hasAttribute("aria-label")) return;
      cell.id = id;
      cell.quantity = quantity;
      const name = id.slice("minecraft:".length).replaceAll("_", " ");
      cell.label.textContent = name;
      cell.count.textContent = quantity > 1 ? String(quantity) : "";
      cell.cell.toggleAttribute("data-filled", Boolean(id));
      cell.cell.setAttribute("aria-label", id ? `${name} × ${quantity}` : `Пустая ячейка ${slot + 1}`);
      cell.cell.title = id ? `${name} × ${quantity}` : "";
    }

    function render() {
      panel.hidden = !enabled || !visible || snapshot === null;
      hotbar.hidden = !showHotbar;
      let filled = 0;
      for (let slot = 0; slot < slotCount; slot++) {
        const item = snapshot?.[slot];
        if (item && (showHotbar || slot >= hotbarCount)) filled++;
        paintCell(cells[slot], item, slot);
      }
      occupancy.textContent = snapshot ? `${filled} / ${showHotbar ? slotCount : slotCount - hotbarCount}` : "";
    }

    function reset() {
      snapshot = null;
      render();
    }

    return {
      enable(value) {
        const next = value === true;
        if (enabled === next) return;
        enabled = next;
        if (!enabled) reset();
        else render();
      },
      visible(value) {
        const next = value === true;
        if (visible === next) return;
        visible = next;
        render();
      },
      includeHotbar(value) {
        const next = value === true;
        if (showHotbar === next) return;
        showHotbar = next;
        render();
      },
      update(slots) {
        if (slots === null) {
          reset();
          return true;
        }
        if (!Array.isArray(slots) || slots.length > slotCount) return false;
        const next = Array(slotCount).fill(null);
        for (const item of slots) {
          if (!item || !Number.isInteger(item.slot) || item.slot < 0 || item.slot >= slotCount || next[item.slot] ||
              typeof item.id !== "string" || !itemId.test(item.id) || item.id === "minecraft:air" ||
              !Number.isInteger(item.count) || item.count < 1 || item.count > 99) return false;
          next[item.slot] = {id: item.id, count: item.count};
        }
        snapshot = next;
        render();
        return true;
      },
      reset,
    };
  }

  window.createRIMVISUALSInventoryHud = createRIMVISUALSInventoryHud;
})();
