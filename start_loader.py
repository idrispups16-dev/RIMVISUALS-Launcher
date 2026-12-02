"""Start the isolated RIMVISUALS Loader on Windows."""

import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent
APP = next((path for path in (ROOT / "outputs" / "RIMVISUALS-Interface", ROOT / "app")
            if (path / "package.json").is_file()), ROOT / "outputs" / "RIMVISUALS-Interface")
REQUIRED_FILES = ("package.json", "overlay-main.cjs", "overlay-preload.cjs", "index.html", "interface.js",
                  "window_watch.py", "game_focus.py", "minecraft_detect.py", "session-compat.cjs", "trace.cjs", "game_info.py")
RUNTIME_FILES = ("icudtl.dat", "resources.pak", "ffmpeg.dll")


def local_settings():
    file = ROOT / "loader-local.json"
    if not file.is_file():
        return {}
    settings = json.loads(file.read_text(encoding="utf-8-sig"))
    if not isinstance(settings, dict) or any(
        not isinstance(value, str) for value in settings.values()
    ):
        raise ValueError("loader-local.json должен содержать настройки в виде строк.")
    return settings


def find_runtime(explicit, env, settings):
    candidates = [ROOT / "runtime" / "electron.exe", APP / "runtime" / "electron.exe",
                  ROOT / "work" / "rim-electron" / "electron.exe"]
    chosen = explicit or env.get("RIMVISUALS_ELECTRON")
    if not chosen:
        chosen = next((path for path in candidates if path.is_file()), None) or settings.get("electron")
    if not chosen:
        raise ValueError("Не найден компонент: Electron x64 (electron.exe). Скачай Electron для Windows x64 "
                         "с github.com/electron/electron/releases, распакуй целиком в папку runtime рядом "
                         "со start_loader.py или укажи путь: --electron \"C:\\путь\\electron.exe\".")
    binary = Path(chosen).expanduser()
    if not binary.is_absolute() and not explicit and not env.get("RIMVISUALS_ELECTRON"):
        binary = ROOT / binary
    binary = binary.resolve()
    if not binary.is_file():
        raise ValueError(f"Не найден компонент: Electron ({binary}). Проверь путь или распакуй Electron в runtime.")
    missing = [name for name in RUNTIME_FILES if not binary.with_name(name).is_file()]
    if missing:
        raise ValueError("Не найден компонент: файлы Electron рядом с electron.exe: " + ", ".join(missing)
                         + ". Распакуй архив Electron целиком.")
    return binary


def missing_files():
    return [name for name in REQUIRED_FILES if not (APP / name).is_file()]


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="RIMVISUALS Loader")
    parser.add_argument("--electron", help="путь к electron.exe")
    parser.add_argument("--game-dir", help="папка профиля Minecraft")
    parser.add_argument("--check", action="store_true", help="проверить готовность к запуску")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--attach", action="store_true", help="ждать Minecraft без окна Loader")
    mode.add_argument("--preview-image", type=Path, help="сохранить снимок Loader")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("Не найден компонент: Windows. Loader работает только в Windows.")
    if struct.calcsize("P") != 8:
        parser.error("Не найден компонент: Python x64. Установи 64-разрядный Python 3.14.")
    if sys.version_info < (3, 10):
        parser.error("Нужен Python 3.14 x64 (минимум 3.10).")
    absent = missing_files()
    if absent:
        parser.error("Не найден компонент: " + ", ".join(absent) + f" в {APP}. Распакуй архив целиком.")
    try:
        settings = local_settings()
        binary = find_runtime(args.electron, os.environ, settings)
        profile = args.game_dir or settings.get("game_dir")
        game_dir = (Path(profile).expanduser() if profile else Path(os.environ["APPDATA"]) / ".minecraft").resolve()
        if profile and not game_dir.is_dir():
            raise ValueError(f"Папка профиля Minecraft не найдена: {game_dir}")
    except (KeyError, OSError, ValueError) as error:
        parser.error(str(error))
    if args.check:
        print("RIMVISUALS Loader готов к запуску.")
        return 0

    state = (Path(tempfile.mkdtemp(prefix="rim-loader-capture-")) if args.preview_image
             else ROOT / ".loader-state")
    state.mkdir(exist_ok=True)
    env = {**os.environ, "PYTHONUTF8": "1", "RIMVISUALS_PYTHON": sys.executable,
           "RIMVISUALS_GAME_DIR": str(game_dir),
           "RIMVISUALS_EXPLICIT_GAME_DIR": "1" if profile else "0",
           "RIMVISUALS_PROTOTYPE_STATE": str(state),
           "RIMVISUALS_ATTACH": "1" if args.attach else "0",
           "RIMVISUALS_OVERLAY_DEMO": "0"}
    if args.preview_image:
        env["RIMVISUALS_LOADER_SCREENSHOT"] = str(args.preview_image.resolve())
    else:
        env.pop("RIMVISUALS_LOADER_SCREENSHOT", None)
    print("Запускаю RIMVISUALS Loader", flush=True)
    try:
        completed = subprocess.run([str(binary), str(APP)], cwd=APP, env=env, check=False)
        return completed.returncode
    except OSError as error:
        print(f"Windows не смог запустить Electron: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
