"""Write the module table: channel, versions, what is verified. Run after build_module_table.cjs."""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
data = root / "work" / "module_table.json"
subprocess.run(["node", str(root / "work" / "build_module_table.cjs"), str(data)], check=True, stdout=subprocess.DEVNULL)
rows = json.loads(data.read_text(encoding="utf-8"))
data.unlink()

TESTS = {
    "reaper": "check_reaper.py: математика поз, след по лезвию, ссылки функций, очередь убийств",
    "inventory-hud": "check_inventory_hud.cjs", "target-hud": "check_target_hud.cjs",
    "hurt-camera": "check_hurt_camera.cjs", "sound-controller": "check_sound_options.cjs",
    "potion-hud": "check_player_hud.cjs", "cps-hud": "check_player_hud.cjs",
    "keystrokes-hud": "check_player_hud.cjs", "speed-hud": "check_player_hud.cjs",
    "armor-hud": "check_player_hud.cjs", "session-hud": "check_player_hud.cjs",
}
GENERIC = {
    "Датапак в мире": "сборка пакета, ссылки function/advancement, валидный JSON",
    "Ресурс-пак (экспорт из ClickGUI)": "check_resource_presets.py",
    "Оверлей поверх окна": "синтаксис JS; поведение не проверялось",
    "Профиль Minecraft (options.txt)": "check_hurt_camera.cjs",
    "Только предпросмотр": "нет",
}
VERSIONS = {
    "Датапак в мире": "1.21.11, одиночный мир. 1.21.4: пакет эффектов не собран (кроме отдельного пакета JumpCircles)",
    "Ресурс-пак (экспорт из ClickGUI)": "1.21.11 (pack_format ресурс-пака 1.21.11)",
    "Оверлей поверх окна": "любая версия Minecraft Java (окно находится независимо от версии)",
    "Профиль Minecraft (options.txt)": "1.21.11",
    "Только предпросмотр": "не применяется в игре",
}
lines = ["# Таблица модулей ClickGUI (по interface.js)", "",
         "Колонка «В игре» везде «не проверено»: в окружении сборки нет Minecraft, Windows и Electron. "
         "«Автотесты» означают проверку генераторов и логики, а не вид эффекта на экране. Версии указывают, "
         "для чего собран пакет, а не где модуль проверен.", "",
         "| Модуль | Группа | Что включает | Версии | Автотесты | В игре |", "|---|---|---|---|---|---|"]
for row in rows:
    test = TESTS.get(row["id"], GENERIC[row["channel"]])
    name = row["name"] + (f" ({', '.join(row['variants'])})" if row["variants"] else "")
    lines.append(f"| {name} | {row['category']} | {row['channel']} | {VERSIONS[row['channel']]} | {test} | не проверено |")
out = root / "outputs" / "RIMVISUALS-Vanilla" / "Таблица-модулей.md"
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(out, len(rows))
