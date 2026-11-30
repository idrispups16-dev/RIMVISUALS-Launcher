"""Magnify one selected Minecraft client through a Windows DWM thumbnail.

Hold the selected key while playing in the foreground Minecraft window. The center crop contains
the complete composited client frame, including Minecraft's HUD and menus.
Windowed or borderless Minecraft needs a live DWM surface for this to work.
"""

import argparse
import ctypes as c
from ctypes import wintypes as w
import json
import math
from pathlib import PureWindowsPath
import sys
import time

from window_watch import (CursorInfo, api, cursor_info, foreground_window, game_details,
                          is_minimized, is_visible, is_window, key_state)


WS_POPUP = 0x80000000
WS_EX_TOPMOST = 0x00000008
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000
GWL_EXSTYLE = -20
GA_ROOT = 2
SW_HIDE = 0
SW_SHOWNA = 8
SWP_NOACTIVATE = 0x0010
LWA_ALPHA = 0x00000002
DWM_TNP_RECTDESTINATION = 0x01
DWM_TNP_RECTSOURCE = 0x02
DWM_TNP_OPACITY = 0x04
DWM_TNP_VISIBLE = 0x08
DWM_TNP_SOURCECLIENTAREAONLY = 0x10
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
SYNCHRONIZE = 0x00100000
WAIT_TIMEOUT = 0x00000102
STD_INPUT_HANDLE = -10
FILE_TYPE_PIPE = 3
CURSOR_SHOWING = 1
PM_REMOVE = 1
WM_QUIT = 0x0012


class ThumbnailProperties(c.Structure):
    _fields_ = [
        ("flags", w.DWORD), ("destination", w.RECT), ("source", w.RECT),
        ("opacity", w.BYTE), ("visible", w.BOOL), ("client_area_only", w.BOOL),
    ]


def bind(library, name, result, *arguments):
    function = getattr(library, name)
    function.restype = result
    function.argtypes = arguments
    return function


dwm = c.WinDLL("dwmapi", use_last_error=True)
kernel = c.WinDLL("kernel32", use_last_error=True)
register_thumbnail = bind(dwm, "DwmRegisterThumbnail", c.c_long, w.HWND, w.HWND, c.POINTER(w.HANDLE))
update_thumbnail = bind(dwm, "DwmUpdateThumbnailProperties", c.c_long, w.HANDLE, c.POINTER(ThumbnailProperties))
unregister_thumbnail = bind(dwm, "DwmUnregisterThumbnail", c.c_long, w.HANDLE)
open_process = bind(kernel, "OpenProcess", w.HANDLE, w.DWORD, w.BOOL, w.DWORD)
close_handle = bind(kernel, "CloseHandle", w.BOOL, w.HANDLE)
process_image = bind(kernel, "QueryFullProcessImageNameW", w.BOOL, w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD))
wait_for_process = bind(kernel, "WaitForSingleObject", w.DWORD, w.HANDLE, w.DWORD)
get_std_handle = bind(kernel, "GetStdHandle", w.HANDLE, w.DWORD)
file_type = bind(kernel, "GetFileType", w.DWORD, w.HANDLE)
peek_pipe = bind(kernel, "PeekNamedPipe", w.BOOL, w.HANDLE, w.LPVOID, w.DWORD,
                 c.POINTER(w.DWORD), c.POINTER(w.DWORD), c.POINTER(w.DWORD))
set_dpi_awareness = api("SetProcessDpiAwarenessContext", w.BOOL, c.c_void_p)
get_thread_dpi = api("GetThreadDpiAwarenessContext", c.c_void_p)
same_dpi_context = api("AreDpiAwarenessContextsEqual", w.BOOL, c.c_void_p, c.c_void_p)
window_thread_process = api("GetWindowThreadProcessId", w.DWORD, w.HWND, c.POINTER(w.DWORD))
get_ancestor = api("GetAncestor", w.HWND, w.HWND, w.UINT)
client_rect = api("GetClientRect", w.BOOL, w.HWND, c.POINTER(w.RECT))
client_to_screen = api("ClientToScreen", w.BOOL, w.HWND, c.POINTER(w.POINT))
window_style = api("GetWindowLongW", w.LONG, w.HWND, c.c_int)
create_window = api("CreateWindowExW", w.HWND, w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD,
                    c.c_int, c.c_int, c.c_int, c.c_int, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID)
set_alpha = api("SetLayeredWindowAttributes", w.BOOL, w.HWND, w.DWORD, w.BYTE, w.DWORD)
place_window = api("SetWindowPos", w.BOOL, w.HWND, w.HWND, c.c_int, c.c_int, c.c_int, c.c_int, w.UINT)
show_window = api("ShowWindow", w.BOOL, w.HWND, c.c_int)
destroy_window = api("DestroyWindow", w.BOOL, w.HWND)
peek_message = api("PeekMessageW", w.BOOL, c.POINTER(w.MSG), w.HWND, w.UINT, w.UINT, w.UINT)
translate_message = api("TranslateMessage", w.BOOL, c.POINTER(w.MSG))
dispatch_message = api("DispatchMessageW", c.c_ssize_t, c.POINTER(w.MSG))


def check_hresult(result, message):
    if result < 0:
        raise OSError(f"{message} (0x{result & 0xFFFFFFFF:08x})")


def window_identity(hwnd):
    pid = w.DWORD()
    thread = window_thread_process(hwnd, c.byref(pid))
    return thread, pid.value


def verify_minecraft(hwnd):
    if not (is_window(hwnd) and get_ancestor(hwnd, GA_ROOT) == hwnd and game_details(hwnd)):
        raise ValueError("The selected window is not a supported Minecraft GLFW window")
    identity = window_identity(hwnd)
    handle = open_process(PROCESS_QUERY_LIMITED_INFORMATION, False, identity[1])
    if not handle:
        raise c.WinError(c.get_last_error())
    try:
        path = c.create_unicode_buffer(32768)
        size = w.DWORD(len(path))
        if not process_image(handle, 0, path, c.byref(size)):
            raise c.WinError(c.get_last_error())
        if PureWindowsPath(path.value).name.casefold() not in {"java.exe", "javaw.exe"}:
            raise ValueError("The selected Minecraft window is not owned by Java")
    finally:
        close_handle(handle)
    return identity


def enable_physical_coordinates():
    per_monitor_aware_v2 = c.c_void_p(-4)
    if not set_dpi_awareness(per_monitor_aware_v2):
        error = c.get_last_error()
        if not same_dpi_context(get_thread_dpi(), per_monitor_aware_v2):
            raise c.WinError(error)


def frame_geometry(hwnd):
    frame = w.RECT()
    origin = w.POINT()
    if not client_rect(hwnd, c.byref(frame)) or not client_to_screen(hwnd, c.byref(origin)):
        return None
    width, height = frame.right - frame.left, frame.bottom - frame.top
    if width < 2 or height < 2:
        return None
    topmost = bool(window_style(hwnd, GWL_EXSTYLE) & WS_EX_TOPMOST)
    return origin.x, origin.y, width, height, topmost


def center_crop(width, height, factor):
    crop_width = max(1, round(width / factor))
    crop_height = max(1, round(height / factor))
    left, top = (width - crop_width) // 2, (height - crop_height) // 2
    return w.RECT(left, top, left + crop_width, top + crop_height)


def create_overlay():
    styles = WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW
    hwnd = create_window(styles, "Static", None, WS_POPUP, 0, 0, 1, 1, None, None, None, None)
    if not hwnd:
        raise c.WinError(c.get_last_error())
    # A constant alpha uses redirected layered composition and preserves click-through.
    if not set_alpha(hwnd, 0, 254, LWA_ALPHA):
        error = c.get_last_error()
        destroy_window(hwnd)
        raise c.WinError(error)
    return hwnd


def draw_zoom(overlay, thumbnail, geometry, factor):
    x, y, width, height, topmost = geometry
    if topmost:
        above_game = w.HWND(-1)  # HWND_TOPMOST
    elif window_style(overlay, GWL_EXSTYLE) & WS_EX_TOPMOST:
        above_game = w.HWND(-2)  # HWND_NOTOPMOST
    else:
        above_game = w.HWND(0)  # HWND_TOP
    if not place_window(overlay, above_game, x, y, width, height, SWP_NOACTIVATE):
        raise c.WinError(c.get_last_error())
    properties = ThumbnailProperties(
        DWM_TNP_RECTDESTINATION | DWM_TNP_RECTSOURCE | DWM_TNP_OPACITY
        | DWM_TNP_VISIBLE | DWM_TNP_SOURCECLIENTAREAONLY,
        w.RECT(0, 0, width, height), center_crop(width, height, factor), 255, True, True,
    )
    check_hresult(update_thumbnail(thumbnail, c.byref(properties)), "Windows could not update the live zoom")


def hide_zoom(overlay, thumbnail):
    show_window(overlay, SW_HIDE)
    properties = ThumbnailProperties(flags=DWM_TNP_VISIBLE, visible=False)
    check_hresult(update_thumbnail(thumbnail, c.byref(properties)), "Windows could not pause the live zoom")


def drain_messages():
    message = w.MSG()
    while peek_message(c.byref(message), None, 0, 0, PM_REMOVE):
        if message.message == WM_QUIT:
            return False
        translate_message(c.byref(message))
        dispatch_message(c.byref(message))
    return True


def play_has_focus(selected, cursor):
    return (foreground_window() == selected and is_visible(selected) and not is_minimized(selected)
            and cursor_info(c.byref(cursor)) and not cursor.flags & CURSOR_SHOWING)


def monitor_zoom(selected, identity, overlay, thumbnail, key, factor, parent, input_pipe):
    cursor = CursorInfo(size=c.sizeof(CursorInfo))
    layout = None
    while drain_messages() and is_window(selected) and is_window(overlay) and window_identity(selected) == identity:
        if parent and wait_for_process(parent, 0) != WAIT_TIMEOUT:
            return
        if input_pipe and not peek_pipe(input_pipe, None, 0, None, None, None):
            return
        focused = play_has_focus(selected, cursor)
        held = focused and key_state(key) < 0
        geometry = frame_geometry(selected) if held else None
        if geometry and foreground_window() == selected and game_details(selected):
            if geometry != layout:
                draw_zoom(overlay, thumbnail, geometry, factor)
                if play_has_focus(selected, cursor) and key_state(key) < 0:
                    show_window(overlay, SW_SHOWNA)
                    layout = geometry
                else:
                    hide_zoom(overlay, thumbnail)
                    layout = None
        elif layout is not None:
            hide_zoom(overlay, thumbnail)
            layout = None
        time.sleep(.015 if focused else .040)


def start_zoom(selected, key, factor, parent_pid, stop_on_stdin_close):
    enable_physical_coordinates()
    identity = verify_minecraft(selected)
    input_pipe = get_std_handle(STD_INPUT_HANDLE) if stop_on_stdin_close else None
    if stop_on_stdin_close and (not input_pipe or file_type(input_pipe) != FILE_TYPE_PIPE):
        raise ValueError("Closing standard input requires an input pipe")
    parent = open_process(SYNCHRONIZE, False, parent_pid) if parent_pid else None
    if parent_pid and not parent:
        raise c.WinError(c.get_last_error())
    overlay = None
    thumbnail = w.HANDLE()
    try:
        overlay = create_overlay()
        check_hresult(register_thumbnail(overlay, selected, c.byref(thumbnail)), "Windows could not open a live Minecraft thumbnail")
        print(json.dumps({"ready": True, "window": str(selected)}), flush=True)
        monitor_zoom(selected, identity, overlay, thumbnail, key, factor, parent, input_pipe)
    finally:
        if overlay and is_window(overlay):
            show_window(overlay, SW_HIDE)
        if thumbnail.value:
            unregister_thumbnail(thumbnail)
        if overlay and is_window(overlay):
            destroy_window(overlay)
        if parent:
            close_handle(parent)


def hold_key(value):
    value = value.upper()
    if len(value) == 1 and ("A" <= value <= "Z" or "0" <= value <= "9"):
        return ord(value)
    if value in {f"F{number}" for number in range(1, 13)}:
        return 0x6F + int(value[1:])
    raise argparse.ArgumentTypeError("Choose a letter, digit, or function key from F1 through F12")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("window", type=int, help="The selected Minecraft window handle")
    parser.add_argument("--key", type=hold_key, default="C", help="Hold this key to zoom (default C)")
    parser.add_argument("--factor", type=float, default=2.0, help="Magnification between 1.25 and 4 (default 2)")
    parser.add_argument("--parent-pid", type=int, help="Exit when the calling app closes")
    parser.add_argument("--stop-on-stdin-close", action="store_true", help="Exit when the calling app closes the input pipe")
    args = parser.parse_args()
    if not 0 < args.window < (1 << (c.sizeof(w.HWND) * 8)):
        parser.error("Invalid Minecraft window handle")
    if args.parent_pid is not None and not 0 < args.parent_pid < 2 ** 32:
        parser.error("Invalid parent process ID")
    if not math.isfinite(args.factor) or not 1.25 <= args.factor <= 4:
        parser.error("Magnification must be between 1.25 and 4")
    try:
        start_zoom(args.window, args.key, args.factor, args.parent_pid, args.stop_on_stdin_close)
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
