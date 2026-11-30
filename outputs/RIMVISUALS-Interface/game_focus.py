"""Bring the exact window selected in RIMVISUALS Loader to the foreground."""

from ctypes import wintypes as w
import sys
import time

from window_watch import api, foreground_window, game_details, is_minimized, is_visible, is_window, window_pid


restore_window = api('ShowWindowAsync', w.BOOL, w.HWND, w.INT)
set_foreground = api('SetForegroundWindow', w.BOOL, w.HWND)


def selected_window(hwnd, pid, version):
    if not is_window(hwnd) or not is_visible(hwnd) or window_pid(hwnd) != pid:
        return False
    return (game_details(hwnd) or {}).get('version') == version


def activate(hwnd, pid, version, owner=None):
    if not selected_window(hwnd, pid, version):
        return False
    active = foreground_window()
    if active == hwnd:
        return True
    if owner is not None and active != owner:
        return False
    if is_minimized(hwnd):
        restore_window(hwnd, 9)  # SW_RESTORE
    set_foreground(hwnd)
    deadline = time.monotonic() + .5
    while time.monotonic() < deadline:
        if foreground_window() == hwnd:
            return selected_window(hwnd, pid, version)
        time.sleep(.015)
    return False


if __name__ == '__main__':
    mode, hwnd, pid, version, *owner = sys.argv[1:]
    if mode == 'check':
        success = selected_window(int(hwnd), int(pid), version)
    elif mode == 'focus':
        success = activate(int(hwnd), int(pid), version, int(owner[0]))
    else:
        success = False
    sys.exit(0 if success else 1)
