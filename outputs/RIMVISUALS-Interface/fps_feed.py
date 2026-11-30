"""Read only Minecraft's FPS event using the JVM's built-in flight recorder."""

import ctypes as c
from ctypes import wintypes as w
import os
from pathlib import Path
import re
import subprocess
import sys
import threading

from window_watch import api, game_details


def java_process(hwnd):
    info = game_details(hwnd)
    if not info or info['version'] != '1.21.11' or not info['singleplayer']:
        raise RuntimeError('Minecraft 1.21.11 singleplayer window unavailable')
    pid = w.DWORD()
    api('GetWindowThreadProcessId', w.DWORD, w.HWND, c.POINTER(w.DWORD))(hwnd, c.byref(pid))
    kernel = c.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = (w.DWORD, w.BOOL, w.DWORD)
    kernel.OpenProcess.restype = w.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = (w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD))
    kernel.QueryFullProcessImageNameW.restype = w.BOOL
    kernel.CloseHandle.argtypes = (w.HANDLE,)
    handle = kernel.OpenProcess(0x1000, False, pid.value)
    if not handle:
        raise c.WinError(c.get_last_error())
    try:
        image = c.create_unicode_buffer(32768)
        length = w.DWORD(len(image))
        if not kernel.QueryFullProcessImageNameW(handle, 0, image, c.byref(length)):
            raise c.WinError(c.get_last_error())
        java = Path(image.value)
        if java.name.lower() not in ('java.exe', 'javaw.exe'):
            raise RuntimeError('Minecraft does not use a recognized Java executable')
        return pid.value, java.parent
    finally:
        kernel.CloseHandle(handle)


def run_feed(pid, java_bin, stop):
    if not (java_bin / 'jcmd.exe').is_file():
        configured = Path(os.environ.get('JAVA_HOME', ''))
        if not configured.is_absolute():
            raise RuntimeError('JDK diagnostics unavailable')
        java_bin = configured / 'bin'
    if not all((java_bin / name).is_file() for name in ('jcmd.exe', 'java.exe')):
        raise RuntimeError('JDK diagnostics unavailable')
    if stop.is_set():
        return

    def command(*arguments):
        return subprocess.run([java_bin / 'jcmd.exe', str(pid), *arguments],
                              capture_output=True, text=True, errors='replace', timeout=7,
                              creationflags=subprocess.CREATE_NO_WINDOW, check=True).stdout

    recording = f'RIMVISUALS_FPS_{os.getpid()}'
    reader = None
    try:
        command('JFR.start', f'name={recording}', 'settings=none', 'maxage=20s',
                '+minecraft.ClientFps#enabled=true', '+minecraft.ClientFps#period=1s')
        if stop.is_set():
            return
        config = command('JFR.configure')
        match = re.search(r'^\s*Repository path:\s*(.+?)\s*$', config, re.MULTILINE)
        if not match:
            raise RuntimeError('Java Flight Recorder repository unavailable')
        repository = Path(match[1])
        if not repository.is_absolute() or not repository.is_dir():
            raise RuntimeError('Java Flight Recorder repository unavailable')
        source = Path(__file__).with_name('FpsFeed.java')
        reader = subprocess.Popen([java_bin / 'java.exe', source, repository], stdin=subprocess.DEVNULL,
                                  creationflags=subprocess.CREATE_NO_WINDOW)
        while not stop.wait(.25):
            if reader.poll() is not None:
                return
    finally:
        try:
            if reader is not None and reader.poll() is None:
                reader.terminate()
                reader.wait(timeout=3)
        finally:
            try:
                command('JFR.stop', f'name={recording}')
            except (OSError, subprocess.SubprocessError):
                pass


def main(hwnd):
    stop = threading.Event()

    def until_closed():
        sys.stdin.readline()
        stop.set()

    threading.Thread(target=until_closed, daemon=True).start()
    run_feed(*java_process(hwnd), stop)


if __name__ == '__main__':
    try:
        main(int(sys.argv[1]))
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(str(error), file=sys.stderr)
