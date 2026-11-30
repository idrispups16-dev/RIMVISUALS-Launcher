"""Read or change Windows session volume for one selected Minecraft window."""

from contextlib import ExitStack, contextmanager
import ctypes as c
from ctypes import wintypes as w
import json
from pathlib import Path
import sys
from uuid import UUID

from window_watch import api, game_details, is_visible


class AudioError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class GUID(c.Structure):
    _fields_ = [("data1", w.DWORD), ("data2", w.WORD), ("data3", w.WORD),
                ("data4", c.c_ubyte * 8)]


CLSID_DEVICE_ENUMERATOR = GUID.from_buffer_copy(UUID("bcde0395-e52f-467c-8e3d-c4579291692e").bytes_le)
IID_DEVICE_ENUMERATOR = GUID.from_buffer_copy(UUID("a95664d2-9614-4f35-a746-de8db63617e6").bytes_le)
IID_SESSION_MANAGER = GUID.from_buffer_copy(UUID("77aa99a0-1bd6-484f-8bc7-2c654c9a9b6f").bytes_le)
IID_SESSION_CONTROL = GUID.from_buffer_copy(UUID("bfb7ff88-7239-4fc9-8fa2-07c950be9c6d").bytes_le)
IID_SESSION_VOLUME = GUID.from_buffer_copy(UUID("87ce5498-68d6-44e5-9215-6da47ef883d8").bytes_le)

HRESULT = c.c_long
REFGUID = c.POINTER(GUID)
CLSCTX_ALL = 0x17
COINIT_MULTITHREADED = 0
E_RENDER = 0
DEVICE_STATE_ACTIVE = 1
SESSION_STATE_ACTIVE = 1
SESSION_STATE_INACTIVE = 0
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
SYNCHRONIZE = 0x100000
WAIT_TIMEOUT = 258

kernel = c.WinDLL("kernel32", use_last_error=True)
ole = c.WinDLL("ole32")


def function(dll, name, result, *arguments):
    fn = getattr(dll, name)
    fn.restype = result
    fn.argtypes = arguments
    return fn


window_pid = api("GetWindowThreadProcessId", w.DWORD, w.HWND, c.POINTER(w.DWORD))
open_process = function(kernel, "OpenProcess", w.HANDLE, w.DWORD, w.BOOL, w.DWORD)
image_name = function(kernel, "QueryFullProcessImageNameW", w.BOOL,
                      w.HANDLE, w.DWORD, w.LPWSTR, c.POINTER(w.DWORD))
close_handle = function(kernel, "CloseHandle", w.BOOL, w.HANDLE)
wait_handle = function(kernel, "WaitForSingleObject", w.DWORD, w.HANDLE, w.DWORD)
co_initialize = function(ole, "CoInitializeEx", HRESULT, c.c_void_p, w.DWORD)
co_uninitialize = function(ole, "CoUninitialize", None)
co_create = function(ole, "CoCreateInstance", HRESULT,
                     REFGUID, c.c_void_p, w.DWORD, REFGUID, c.POINTER(c.c_void_p))


def check_hr(result, method):
    if result < 0:
        raise AudioError("windows", f"Windows Audio: {method} (0x{result & 0xffffffff:08X}).")


@contextmanager
def com_apartment():
    check_hr(co_initialize(None, COINIT_MULTITHREADED), "CoInitializeEx")
    try:
        yield
    finally:
        co_uninitialize()


class ComRef:
    """A counted reference to a Windows SDK COM interface."""

    def __init__(self, value):
        if not value:
            raise AudioError("windows", "Windows Audio не вернула нужный интерфейс.")
        self.value = value

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.call(2, w.ULONG, ())  # IUnknown::Release

    def call(self, slot, result, arguments, *values):
        vtable = c.cast(self.value, c.POINTER(c.POINTER(c.c_void_p))).contents
        method = c.WINFUNCTYPE(result, c.c_void_p, *arguments)(vtable[slot])
        return method(self.value, *values)

    def output(self, slot, name, kind, arguments=(), *values):
        result = kind()
        status = self.call(slot, HRESULT, (*arguments, c.POINTER(kind)), *values, c.byref(result))
        check_hr(status, name)
        return result.value

    def interface(self, slot, name, arguments=(), *values):
        return ComRef(self.output(slot, name, c.c_void_p, arguments, *values))

    def query(self, iid):
        return self.interface(0, "QueryInterface", (REFGUID,), c.byref(iid))


def device_enumerator():
    pointer = c.c_void_p()
    status = co_create(c.byref(CLSID_DEVICE_ENUMERATOR), None, CLSCTX_ALL,
                       c.byref(IID_DEVICE_ENUMERATOR), c.byref(pointer))
    check_hr(status, "CoCreateInstance")
    return ComRef(pointer.value)


def enumerate_sessions(visit):
    with device_enumerator() as devices:
        with devices.interface(3, "EnumAudioEndpoints", (c.c_int, w.DWORD),
                               E_RENDER, DEVICE_STATE_ACTIVE) as endpoints:
            endpoint_count = endpoints.output(3, "IMMDeviceCollection::GetCount", w.UINT)
            session_count = 0
            for index in range(endpoint_count):
                with endpoints.interface(4, "IMMDeviceCollection::Item", (w.UINT,), index) as endpoint:
                    with endpoint.interface(3, "IMMDevice::Activate", (REFGUID, w.DWORD, c.c_void_p),
                                            c.byref(IID_SESSION_MANAGER), CLSCTX_ALL, None) as manager:
                        with manager.interface(5, "GetSessionEnumerator") as sessions:
                            count = sessions.output(3, "IAudioSessionEnumerator::GetCount", c.c_int)
                            session_count += count
                            for session_index in range(count):
                                with sessions.interface(4, "GetSession", (c.c_int,), session_index) as control:
                                    visit(control)
    return endpoint_count, session_count


def session_pid(control):
    result = w.DWORD()
    status = control.call(14, HRESULT, (c.POINTER(w.DWORD),), c.byref(result))
    # AUDCLNT_S_NO_SINGLE_PROCESS can return a PID for a shared session. Only S_OK is safe.
    return result.value if status == 0 and result.value else None


def session_state(control):
    return control.output(3, "IAudioSessionControl::GetState", c.c_int)


def verified_window_pid(hwnd):
    details = game_details(hwnd) if hwnd and is_visible(hwnd) else None
    pid = w.DWORD()
    if not details or details["version"] != "1.21.11" or not window_pid(hwnd, c.byref(pid)) or not pid.value:
        raise AudioError("window", "Окно Minecraft 1.21.11 недоступно.")
    return pid.value


@contextmanager
def verified_game(hwnd):
    pid = verified_window_pid(hwnd)
    process = open_process(PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE, False, pid)
    if not process:
        raise AudioError("window", "Процесс выбранного Minecraft недоступен.")
    try:
        image = c.create_unicode_buffer(32768)
        length = w.DWORD(len(image))
        if not image_name(process, 0, image, c.byref(length)) or Path(image.value).name.lower() not in ("java.exe", "javaw.exe"):
            raise AudioError("window", "Выбранное окно не принадлежит Java-версии Minecraft.")

        def verify():
            if wait_handle(process, 0) != WAIT_TIMEOUT or verified_window_pid(hwnd) != pid:
                raise AudioError("window", "Выбранное окно Minecraft изменилось.")

        verify()
        yield pid, verify
    finally:
        close_handle(process)


class SessionVolume:
    def __init__(self, control, volume, pid, state):
        self.control = control
        self.volume = volume
        self.pid = pid
        self.state = state

    def check_owner(self):
        if (session_pid(self.control) != self.pid or
                session_state(self.control) not in (SESSION_STATE_INACTIVE, SESSION_STATE_ACTIVE)):
            raise AudioError("no-session", "Аудиосессия Minecraft завершилась.")

    def read(self):
        self.check_owner()
        volume = self.volume.output(4, "ISimpleAudioVolume::GetMasterVolume", c.c_float)
        muted = self.volume.output(6, "ISimpleAudioVolume::GetMute", w.BOOL)
        return volume, bool(muted)

    def write(self, field, value):
        self.check_owner()
        if field == "volume":
            status = self.volume.call(3, HRESULT, (c.c_float, REFGUID), value, None)
            check_hr(status, "ISimpleAudioVolume::SetMasterVolume")
        else:
            status = self.volume.call(5, HRESULT, (w.BOOL, REFGUID), value, None)
            check_hr(status, "ISimpleAudioVolume::SetMute")


def apply_changes(sessions, changes, verify):
    original = [session.read() for session in sessions]
    completed = []
    try:
        for session, (volume, muted) in zip(sessions, original):
            for field, before in (("volume", volume), ("muted", muted)):
                if field not in changes:
                    continue
                after = changes[field]
                if abs(after - before) < 0.000001:
                    continue
                verify()
                session.write(field, after)
                completed.append((session, field, before, after))
    except (AudioError, OSError):
        rollback_failed = False
        for session, field, previous, applied in reversed(completed):
            try:
                verify()
                volume, muted = session.read()
                current = volume if field == "volume" else muted
                if abs(current - applied) < 0.000001:
                    session.write(field, previous)
            except (AudioError, OSError):
                rollback_failed = True
        if rollback_failed:
            raise AudioError("partial", "Часть настроек изменилась. Обнови данные аудиосессии.") from None
        raise


def run_for_window(hwnd, changes):
    with verified_game(hwnd) as (pid, verify), com_apartment(), ExitStack() as retained:
        sessions = []

        def visit(control):
            with ExitStack() as pending:
                details = pending.enter_context(control.query(IID_SESSION_CONTROL))
                if session_pid(details) != pid:
                    return
                state = session_state(details)
                if state not in (SESSION_STATE_INACTIVE, SESSION_STATE_ACTIVE):
                    return
                volume = pending.enter_context(control.query(IID_SESSION_VOLUME))
                retained.enter_context(pending.pop_all())
                sessions.append(SessionVolume(details, volume, pid, state))

        enumerate_sessions(visit)
        if not sessions:
            raise AudioError("no-session", "Нет аудиосессии Minecraft. Воспроизведи звук в игре и обнови.")
        sessions.sort(key=lambda session: session.state, reverse=True)
        verify()
        if changes:
            apply_changes(sessions, changes, verify)
        values = [(round(volume * 100), muted) for volume, muted in (session.read() for session in sessions)]
        volume, muted = values[0]
        return {"ok": True, "volume": volume, "muted": muted, "sessions": len(values),
                "mixed": any(value != values[0] for value in values)}


def parse_request(source):
    if len(source) > 512:
        raise AudioError("request", "Недопустимый запрос аудиосессии.")
    try:
        request = json.loads(source)
    except ValueError:
        raise AudioError("request", "Недопустимый запрос аудиосессии.") from None
    if not isinstance(request, dict):
        raise AudioError("request", "Недопустимый запрос аудиосессии.")
    operation = request.get("op")
    if operation == "read" and len(request) == 1:
        return {}
    if operation != "set" or len(request) < 2 or request.keys() - {"op", "volume", "muted"}:
        raise AudioError("request", "Недопустимый запрос аудиосессии.")
    changes = {}
    if "volume" in request:
        value = request["volume"]
        if type(value) is not int or not 0 <= value <= 100:
            raise AudioError("request", "Громкость должна быть от 0 до 100.")
        changes["volume"] = value / 100
    if "muted" in request:
        value = request["muted"]
        if type(value) is not bool:
            raise AudioError("request", "Недопустимое состояние звука.")
        changes["muted"] = value
    return changes


def probe():
    with com_apartment():
        controls = 0

        def inspect(control):
            nonlocal controls
            with control.query(IID_SESSION_CONTROL) as details:
                if session_pid(details) and session_state(details) in (SESSION_STATE_INACTIVE, SESSION_STATE_ACTIVE):
                    with control.query(IID_SESSION_VOLUME):
                        controls += 1

        endpoints, sessions = enumerate_sessions(inspect)
        return {"ok": True, "endpoints": endpoints, "sessions": sessions, "volumeControls": controls}


def main(arguments):
    try:
        if arguments == ["--probe"]:
            return probe()
        if (len(arguments) != 2 or len(arguments[0]) > 20 or
                not arguments[0].isascii() or not arguments[0].isdecimal()):
            raise AudioError("request", "Недопустимый запрос аудиосессии.")
        selected = int(arguments[0])
        if not 0 < selected < (1 << (c.sizeof(w.HWND) * 8)):
            raise AudioError("window", "Окно Minecraft 1.21.11 недоступно.")
        return run_for_window(selected, parse_request(arguments[1]))
    except AudioError as error:
        return {"ok": False, "code": error.code, "error": str(error)}
    except (OSError, ValueError):
        return {"ok": False, "code": "windows", "error": "Не удалось обратиться к Windows Audio."}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1:])))
