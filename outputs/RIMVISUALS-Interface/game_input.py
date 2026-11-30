"""Enter one bounded RIMVISUALS trigger in the selected local Minecraft world."""

import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import sys
import time

from window_watch import api, foreground_window, game_details, key_state


class CursorInfo(c.Structure):
    _fields_ = [('size', w.DWORD), ('flags', w.DWORD), ('cursor', w.HANDLE), ('position', w.POINT)]


class KeyboardInput(c.Structure):
    _fields_ = [('key', w.WORD), ('scan', w.WORD), ('flags', w.DWORD), ('time', w.DWORD), ('extra', c.c_size_t)]


class MouseInput(c.Structure):
    _fields_ = [('x', w.LONG), ('y', w.LONG), ('data', w.DWORD), ('flags', w.DWORD), ('time', w.DWORD), ('extra', c.c_size_t)]


class InputData(c.Union):
    _fields_ = [('keyboard', KeyboardInput), ('mouse', MouseInput)]


class Input(c.Structure):
    _fields_ = [('kind', w.DWORD), ('data', InputData)]


cursor_info = api('GetCursorInfo', w.BOOL, c.POINTER(CursorInfo))
set_foreground = api('SetForegroundWindow', w.BOOL, w.HWND)
send_input = api('SendInput', w.UINT, w.UINT, c.POINTER(Input), c.c_int)


def cursor_visible():
    info = CursorInfo(c.sizeof(CursorInfo))
    if not cursor_info(c.byref(info)):
        raise RuntimeError('Cannot check game cursor')
    return bool(info.flags & 1)


def require_foreground(hwnd):
    if foreground_window() != hwnd:
        raise RuntimeError('Selected Minecraft window is not in the foreground')


def keystrokes(hwnd, events):
    require_foreground(hwnd)
    inputs = (Input * len(events))(*(Input(1, InputData(keyboard=KeyboardInput(0, scan, flags, 0, 0)))
                                    for scan, flags in events))
    if send_input(len(inputs), inputs, c.sizeof(Input)) != len(inputs):
        raise RuntimeError('Windows refused keyboard input')


def keystroke(hwnd, scan):
    keystrokes(hwnd, ((scan, 8), (scan, 8 | 2)))


def wait_for(check, duration):
    limit = time.monotonic() + duration
    while time.monotonic() < limit:
        if check():
            return True
        time.sleep(.015)
    return False


def submit(hwnd, value, profile):
    info = game_details(hwnd)
    if not info or info['version'] != '1.21.11' or not info['singleplayer']:
        raise RuntimeError('Selected window is not a supported singleplayer world')
    options = (profile / 'options.txt').read_text(encoding='utf-8')
    commands = [option for option in options.splitlines() if option.startswith('key_key.chat:')]
    if commands and commands != ['key_key.chat:key.keyboard.t']:
        raise RuntimeError('This profile uses a custom chat key')
    if foreground_window() != hwnd:
        set_foreground(hwnd)
    if not wait_for(lambda: foreground_window() == hwnd, .55):
        raise RuntimeError('Minecraft did not regain focus')
    if not wait_for(lambda: not cursor_visible() and not any(key_state(key) < 0 for key in (0x10, 0x11, 0x12)), .45):
        raise RuntimeError('Close the current Minecraft screen or release modifier keys')
    keystroke(hwnd, 0x14)

    def opened_chat():
        require_foreground(hwnd)
        return cursor_visible()

    if not wait_for(opened_chat, .45):
        raise RuntimeError('Minecraft did not open chat')
    command = f'/trigger rv.bridge set {value}'
    keystrokes(hwnd, [(ord(letter), flags) for letter in command for flags in (4, 4 | 2)])
    keystroke(hwnd, 0x1C)


if __name__ == '__main__':
    try:
        selected, number, directory = sys.argv[1:]
        hwnd, value = int(selected), int(number)
        if not 65536 <= value <= 2147483647:
            raise ValueError('Invalid RIMVISUALS request')
        submit(hwnd, value, Path(directory))
    except (OSError, RuntimeError, ValueError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
