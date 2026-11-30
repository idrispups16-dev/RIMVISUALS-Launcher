"""Stream read-only CPU and working-set counters for a selected Minecraft window."""

from contextlib import contextmanager
import ctypes as c
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import sys
from threading import Event, Thread
import time

from window_watch import api, game_details, is_visible


PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
SYNCHRONIZE = 0x00100000
WAIT_TIMEOUT = 258
ALL_PROCESSOR_GROUPS = 0xffff


class ProcessMemoryCounters(c.Structure):
    _fields_ = [('size', w.DWORD), ('page_faults', w.DWORD),
                ('peak_working_set', c.c_size_t), ('working_set', c.c_size_t),
                ('peak_paged_pool', c.c_size_t), ('paged_pool', c.c_size_t),
                ('peak_nonpaged_pool', c.c_size_t), ('nonpaged_pool', c.c_size_t),
                ('page_file', c.c_size_t), ('peak_page_file', c.c_size_t)]


kernel = c.WinDLL('kernel32', use_last_error=True)


def kernel_function(name, result, *arguments):
    function = getattr(kernel, name)
    function.restype = result
    function.argtypes = arguments
    return function


window_pid = api('GetWindowThreadProcessId', w.DWORD, w.HWND, c.POINTER(w.DWORD))
open_process = kernel_function('OpenProcess', w.HANDLE, w.DWORD, w.BOOL, w.DWORD)
close_handle = kernel_function('CloseHandle', w.BOOL, w.HANDLE)
wait_handle = kernel_function('WaitForSingleObject', w.DWORD, w.HANDLE, w.DWORD)
image_name = kernel_function('QueryFullProcessImageNameW', w.BOOL,
                             w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD))
process_times = kernel_function('GetProcessTimes', w.BOOL, w.HANDLE, *([c.POINTER(w.FILETIME)] * 4))
process_memory = kernel_function('K32GetProcessMemoryInfo', w.BOOL, w.HANDLE,
                                  c.POINTER(ProcessMemoryCounters), w.DWORD)
processor_count = kernel_function('GetActiveProcessorCount', w.DWORD, w.WORD)


@contextmanager
def open_accounting_handle(pid):
    handle = open_process(PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE, False, pid)
    if not handle:
        raise c.WinError(c.get_last_error())
    try:
        yield handle
    finally:
        close_handle(handle)


def minecraft_window_pid(hwnd):
    pid = w.DWORD()
    if hwnd and is_visible(hwnd) and game_details(hwnd) and window_pid(hwnd, c.byref(pid)):
        return pid.value
    return 0


@contextmanager
def selected_process(hwnd):
    pid = minecraft_window_pid(hwnd)
    if not pid:
        raise ValueError('Selected Minecraft window is unavailable')
    with open_accounting_handle(pid) as handle:
        image = c.create_unicode_buffer(32768)
        length = w.DWORD(len(image))
        if not image_name(handle, 0, image, c.byref(length)):
            raise c.WinError(c.get_last_error())
        if Path(image.value).name.casefold() not in ('java.exe', 'javaw.exe'):
            raise ValueError('Selected Minecraft window does not belong to Java')

        def valid():
            return wait_handle(handle, 0) == WAIT_TIMEOUT and minecraft_window_pid(hwnd) == pid

        if not valid():
            raise ValueError('Selected Minecraft window changed')
        yield handle, valid


def read_counters(handle):
    creation, exit_time, kernel_time, user_time = (w.FILETIME() for _ in range(4))
    if not process_times(handle, *(c.byref(value) for value in (creation, exit_time, kernel_time, user_time))):
        raise c.WinError(c.get_last_error())
    cpu_ticks = sum((value.dwHighDateTime << 32) | value.dwLowDateTime for value in (kernel_time, user_time))
    memory = ProcessMemoryCounters(size=c.sizeof(ProcessMemoryCounters))
    if not process_memory(handle, c.byref(memory), memory.size):
        raise c.WinError(c.get_last_error())
    return cpu_ticks, memory.working_set


def cpu_percent(previous, current, logical_processors):
    if previous is None:
        return None
    ticks = current[0] - previous[0]
    elapsed_ns = current[1] - previous[1]
    if ticks < 0 or elapsed_ns <= 0 or logical_processors <= 0:
        return None
    return min(100.0, round(ticks * 10_000 / (elapsed_ns * logical_processors), 1))


def emit(cpu, working_set):
    print(json.dumps({'cpuPercent': cpu, 'workingSetBytes': working_set}), flush=True)


def monitor(hwnd):
    with selected_process(hwnd) as (handle, valid):
        logical_processors = processor_count(ALL_PROCESSOR_GROUPS) or os.cpu_count() or 1
        stop = Event()

        def wait_for_host():
            try:
                os.read(sys.stdin.fileno(), 1)
            except OSError:
                pass
            stop.set()

        Thread(target=wait_for_host, daemon=True).start()
        previous = None
        while not stop.is_set() and valid():
            ticks, working_set = read_counters(handle)
            current = ticks, time.monotonic_ns()
            if not valid():
                break
            emit(cpu_percent(previous, current, logical_processors), working_set)
            previous = current
            stop.wait(1)


def main(arguments):
    if arguments == ['--probe']:
        with open_accounting_handle(os.getpid()) as handle:
            _, working_set = read_counters(handle)
        emit(None, working_set)
        return 0
    if len(arguments) != 1 or not arguments[0].isascii() or not arguments[0].isdecimal() or len(arguments[0]) > 20:
        raise ValueError('Expected a selected Minecraft window handle')
    hwnd = int(arguments[0])
    if not 0 < hwnd < 1 << (c.sizeof(w.HWND) * 8):
        raise ValueError('Invalid Minecraft window handle')
    monitor(hwnd)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except BrokenPipeError:
        sys.exit(0)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
