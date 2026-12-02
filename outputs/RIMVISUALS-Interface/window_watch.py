"""List Minecraft windows and observe the ClickGUI hotkey."""

import ctypes as c
from ctypes import wintypes as w
import json
import sys
import time

from minecraft_detect import is_game_class, is_java_image, parse_title, shift_decision


user32 = c.WinDLL("user32", use_last_error=True)
kernel32 = c.WinDLL("kernel32", use_last_error=True)
kernel32.OpenProcess.restype = w.HANDLE
kernel32.OpenProcess.argtypes = (w.DWORD, w.BOOL, w.DWORD)
kernel32.QueryFullProcessImageNameW.argtypes = (w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD))
kernel32.CloseHandle.argtypes = (w.HANDLE,)
VK_RSHIFT = 0xA1
PLAY_KEYS = (('KeyW', 0x57), ('KeyA', 0x41), ('KeyS', 0x53), ('KeyD', 0x44),
             ('Space', 0x20), ('ShiftLeft', 0xA0), ('ShiftRight', 0xA1),
             ('MouseLeft', 0x01), ('MouseRight', 0x02))


class CursorInfo(c.Structure):
    _fields_ = [('size', w.DWORD), ('flags', w.DWORD), ('cursor', w.HANDLE), ('point', w.POINT)]


def api(name, result, *arguments):
    fn = getattr(user32, name)
    fn.restype = result
    fn.argtypes = arguments
    return fn


foreground_window = api("GetForegroundWindow", w.HWND)
window_title = api("GetWindowTextW", c.c_int, w.HWND, w.LPWSTR, c.c_int)
window_class = api("GetClassNameW", c.c_int, w.HWND, w.LPWSTR, c.c_int)
client_rect = api("GetClientRect", w.BOOL, w.HWND, c.POINTER(w.RECT))
client_to_screen = api("ClientToScreen", w.BOOL, w.HWND, c.POINTER(w.POINT))
key_state = api("GetAsyncKeyState", c.c_short, c.c_int)
is_minimized = api("IsIconic", w.BOOL, w.HWND)
is_window = api("IsWindow", w.BOOL, w.HWND)
is_visible = api("IsWindowVisible", w.BOOL, w.HWND)
window_thread = api("GetWindowThreadProcessId", w.DWORD, w.HWND, c.POINTER(w.DWORD))
cursor_info = api("GetCursorInfo", w.BOOL, c.POINTER(CursorInfo))
ENUM_CALLBACK = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
enum_windows = api("EnumWindows", w.BOOL, ENUM_CALLBACK, w.LPARAM)


def window_pid(hwnd):
    pid = w.DWORD()
    window_thread(hwnd, c.byref(pid))
    return pid.value


def process_image(pid):
    handle = kernel32.OpenProcess(0x1000, False, pid)
    if not handle:
        return ""
    try:
        buffer = c.create_unicode_buffer(1024)
        size = w.DWORD(len(buffer))
        return buffer.value if kernel32.QueryFullProcessImageNameW(handle, 0, buffer, c.byref(size)) else ""
    finally:
        kernel32.CloseHandle(handle)


def game_details(hwnd):
    name = c.create_unicode_buffer(256)
    window_title(hwnd, name, len(name))
    parsed = parse_title(name.value)
    if not parsed:
        return None
    class_name = c.create_unicode_buffer(64)
    window_class(hwnd, class_name, len(class_name))
    if not is_game_class(class_name.value):
        return None
    pid = window_pid(hwnd)
    image = process_image(pid)
    if not is_java_image(image):
        return None
    return {"id": str(hwnd), "pid": pid, "image": image, **parsed}


def game_windows():
    windows = []

    @ENUM_CALLBACK
    def visit(hwnd, _):
        if is_visible(hwnd):
            details = game_details(hwnd)
            if details is not None:
                windows.append(details)
        return True

    enum_windows(visit, 0)
    return sorted(windows, key=lambda game: game["id"])


def bounds(hwnd):
    if not hwnd or not is_window(hwnd) or is_minimized(hwnd):
        return None
    rectangle = w.RECT()
    origin = w.POINT(0, 0)
    if not client_rect(hwnd, c.byref(rectangle)) or not client_to_screen(hwnd, c.byref(origin)):
        return None
    if rectangle.right < 380 or rectangle.bottom < 300:
        return None
    return {"x": origin.x, "y": origin.y, "width": rectangle.right, "height": rectangle.bottom}


class PlayInput:
    def __init__(self):
        self.previous = None
        self.clicks = [0, 0]
        self.cursor = CursorInfo(size=c.sizeof(CursorInfo))

    def sample(self, focused, right_shift):
        if not focused or not cursor_info(c.byref(self.cursor)) or self.cursor.flags & 1:
            self.previous = None
            return None
        values = {name: right_shift if code == VK_RSHIFT else key_state(code) for name, code in PLAY_KEYS}
        down = frozenset(name for name, value in values.items() if value < 0)
        if self.previous is not None:
            for index, button in enumerate(('MouseLeft', 'MouseRight')):
                if button not in self.previous and (button in down or values[button] & 1):
                    self.clicks[index] += 1
        self.previous = down
        return (sorted(down), *self.clicks)


def main():
    # Report physical pixels. The window host translates them to Electron's screen coordinates.
    api("SetProcessDpiAwarenessContext", w.BOOL, c.c_void_p)(c.c_void_p(-4))
    overlay = int(sys.argv[1])
    previous_hwnd = None
    previous_state = None
    hotkey_down = False
    presses = 0
    shift = None
    game = None
    sequence = 0
    sessions = []
    play_input = PlayInput()
    next_scan = 0.0
    while is_window(overlay):
        hwnd = foreground_window()
        if hwnd != previous_hwnd and hwnd and hwnd != overlay and game_details(hwnd):
            game = hwnd
            next_scan = 0.0
        if game and not is_window(game):
            game = None
            next_scan = 0.0
        now = time.monotonic()
        if now >= next_scan:
            sessions = game_windows()
            next_scan = now + .45
        rectangle = bounds(game)
        active = rectangle is not None and hwnd in (game, overlay)
        world_window = active and hwnd == game
        right_shift = key_state(VK_RSHIFT) if active else 0
        playing = play_input.sample(world_window, right_shift)
        down = right_shift < 0
        # The high bit covers a held key. The latch also catches a short press
        # entirely between two reads when Windows makes that information available.
        decision = shift_decision(down or right_shift & 1, hotkey_down, bool(game), previous_hwnd == game,
                                  bool(playing))
        if decision == "toggle":
            sequence += 1
        if decision not in (None, "held"):
            presses += 1
            shift = {"n": presses, "result": decision, "foreground": hwnd == game,
                     "overlayForeground": hwnd == overlay, "cursorHidden": bool(playing),
                     "game": str(game) if game else None}
        state = (game, active, rectangle, sequence, sessions, playing, presses)
        if state != previous_state:
            print(json.dumps({"id": str(game) if game else None, "active": active, "bounds": rectangle,
                              "toggle": sequence, "sessions": sessions, "playing": playing,
                              "shift": shift}), flush=True)
            previous_state = state
        hotkey_down = down
        previous_hwnd = hwnd
        time.sleep(.010 if active else .045)


if __name__ == "__main__":
    try:
        main()
    except (BrokenPipeError, KeyboardInterrupt):
        pass
