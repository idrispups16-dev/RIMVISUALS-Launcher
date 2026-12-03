# RIMVISUALS Vanilla 0.4.5

Полный стартовый проект для передачи Claude Code. Распакуй архив и открой полученную папку как рабочий каталог. Задание находится в `Промпт-Claude-RIMVISUALS.md`.

- `outputs/RIMVISUALS-Interface/` содержит исходники Windows Loader, ClickGUI, HUD и Jarvis. Точка входа — `start_loader.py` (двойной клик по `Start RIMVISUALS.cmd` делает то же).
- `work/build_vanilla_fx.py` и `work/vanilla_fx_*.py` содержат генераторы датапака, моделей и ресурс-паков. Игровой Kill Effect находится здесь.
- `outputs/RIMVISUALS-Vanilla/` содержит готовые датапак и ресурс-паки для 1.21.11, инструкцию по установке и `Каталог-81.md`.
- `work/build_rim_catalog.py` пересобирает каталог из локального списка `work/module_registry_81.json`.

## Текущий запуск на Windows

Для интерфейса нужны Python 3.14 x64 и распакованный официальный Electron x64. Помести полный дистрибутив Electron в `outputs/RIMVISUALS-Interface/runtime/` или передай путь к `electron.exe`.

```powershell
python outputs/RIMVISUALS-Interface/overlay.py --electron "C:/path/to/electron.exe" --game-dir "C:/path/to/Minecraft profile"
```

Установи `RIMVISUALS-Effects-1.21.11.zip` в `datapacks` тестового мира и включи `RIMVISUALS-Models-1.21.11.zip` в ресурс-паках профиля. После CONNECT нажми правый Shift в игре. Меню датапака открывается по G. При конфликте после предыдущей сборки нажми «Устранить конфликт Right Shift» в Loader при закрытом Minecraft.

## Сборка и проверки

Команды выполняются из корня архива. Для полной пересборки пакета Hand Finish укажи JAR установленного клиента Java Edition 1.21.11.

```powershell
python work/build_vanilla_fx.py --output build/vanilla --vanilla-client "$env:APPDATA/.minecraft/versions/1.21.11/1.21.11.jar"
python work/build_rim_catalog.py
python work/check_resource_presets.py
node --test work/check_native_menu_key.cjs work/check_vanilla_bridge.cjs work/check_player_hud.cjs
```

Подготовить локальный тест браузера можно командой `python work/prepare_bridge_ui_fixture.py`. Открой `work/check_jarvis_live.html` с доступом к вложенным локальным страницам. Тестовые пакеты для официального сервера 1.21.11 создаются командами `python work/build_vanilla_fx_test.py` и `python work/check_vanilla_fx_menu.py build/native-menu-test`. Для серверного GameTest нужен отдельный официальный серверный JAR.

## Запуск Loader (Windows, Python 3.14 x64)

Распакуй Electron для Windows x64 целиком в папку `runtime` рядом со `start_loader.py`, затем одной строкой:

```
py -3.14 start_loader.py
```

Проверка без запуска: `py -3.14 start_loader.py --check`. Путь к папке может содержать пробелы. Если не хватает компонента, сообщение начинается с «Не найден компонент: …». Диагностика правого Shift пишется в `rimvisuals-diagnostics.log` в папке `.loader-state`.

## Проверки

`python -m unittest discover tests`, `node --test work/*.cjs`, `python work/check_detect.py`, `check_reaper.py`, `check_resource_presets.py`, `check_loader_ui.py`, `check_clickgui_ui.py`, `check_jarvis_ui.py`, `check_saves_ui.py`. UI-проверки идут в Chromium с подменённым хостом. Это не клиент Minecraft. Таблица модулей: `outputs/RIMVISUALS-Vanilla/Таблица-модулей.md`.
