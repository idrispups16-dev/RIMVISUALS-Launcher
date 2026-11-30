"""Launch the RIMVISUALS desktop preview on Windows."""

import argparse
import os
from pathlib import Path
import subprocess
import sys


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="RIMVISUALS Loader и предпросмотр поверх Minecraft")
    parser.add_argument("--electron", type=Path, help="Путь к electron.exe из официального Windows x64 архива")
    parser.add_argument("--game-dir", type=Path, help="Папка выбранного профиля Minecraft для связи с миром и чтения серверных сообщений")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true", help="Один раз показать меню и Жнеца в активном окне Minecraft")
    mode.add_argument("--attach", action="store_true", help="Подключиться к открытому одиночному Minecraft без окна Loader")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("Эта версия оверлея предназначена для Windows.")
    root = Path(__file__).resolve().parent
    candidates = [root / "runtime" / "electron.exe", root.parent.parent / "work" / "rim-electron" / "electron.exe"]
    binary = args.electron or next((path for path in candidates if path.is_file()), None)
    if binary is None or not binary.is_file():
        parser.error("Не найден electron.exe. Укажи путь через --electron.")
    print("Ожидаю одиночный мир Minecraft 1.21.11." if args.attach else "Открой Minecraft в окне. В Loader выбери игру и нажми CONNECT.", flush=True)
    env = {**os.environ, "RIMVISUALS_PYTHON": sys.executable}
    test_profile = root.parent.parent / "work" / "minecraft-vanilla-overlay"
    game_dir = args.game_dir or (test_profile if (test_profile / "options.txt").is_file() else Path(os.environ["APPDATA"]) / ".minecraft")
    env["RIMVISUALS_GAME_DIR"] = str(game_dir.resolve())
    env["RIMVISUALS_EXPLICIT_GAME_DIR"] = "1" if args.game_dir else "0"
    if args.demo:
        env["RIMVISUALS_OVERLAY_DEMO"] = "1"
    if args.attach:
        env["RIMVISUALS_ATTACH"] = "1"
    try:
        return subprocess.call([str(binary.resolve()), str(root)], cwd=root, env=env)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
