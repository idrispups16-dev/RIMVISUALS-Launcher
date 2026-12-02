"""Platform-independent Minecraft Java window detection rules.

Kept free of ctypes so the rules can be tested on any system.
"""

import re

# Vanilla, Fabric, Quilt, Forge and most third-party launchers keep the
# "Minecraft[*] <version>[ - <screen or server>]" title. Release (1.21.11),
# snapshot (25w14a), pre-release (1.21.5-pre1) and legacy (1.8.9) versions pass.
TITLE = re.compile(r"Minecraft\*?\s+(?P<version>\d[\w.+\-]*)(?P<rest>.*)", re.DOTALL)
SINGLEPLAYER = re.compile(r"(?:Singleplayer|Одиночная игра)", re.IGNORECASE)
JAVA_IMAGES = ("javaw.exe", "java.exe", "javaw", "java")
RELEASE = re.compile(r"(\d+)\.(\d+)(?:\.(\d+))?")


def parse_title(title):
    """Return version/profile details for a Minecraft Java window title, or None."""
    match = TITLE.fullmatch(title.strip())
    if not match:
        return None
    rest = match["rest"].strip()
    profile = rest[2:].strip() if rest.startswith("- ") else ""
    return {"version": match["version"], "profile": profile,
            "singleplayer": bool(SINGLEPLAYER.fullmatch(profile))}


def is_game_class(name):
    """GLFW (1.13+), LWJGL (up to 1.12) and AWT frames (legacy/launcher wrappers)."""
    return name.startswith(("GLFW", "LWJGL", "SunAwt"))


def is_java_image(path):
    """True when a process image looks like a Java runtime (or is unknown)."""
    if not path:
        return True
    return path.replace("\\", "/").rsplit("/", 1)[-1].lower() in JAVA_IMAGES


def release_parts(version):
    match = RELEASE.match(version)
    if not match:
        return None
    major, minor, patch = match.groups()
    return int(major), int(minor), int(patch or 0)


def shift_decision(pressed, already_down, has_game, was_foreground, cursor_hidden):
    """Name the step that decides what a right Shift press does.

    Chat, inventory and menus show the cursor, so typing capitals there
    must not toggle the menu. None means the key was not pressed.
    """
    if not pressed:
        return None
    if already_down:
        return "held"
    if not has_game:
        return "no-game-window"
    if not was_foreground:
        return "game-not-foreground"
    if not cursor_hidden:
        return "cursor-visible"
    return "toggle"


def should_toggle(pressed, already_down, was_foreground, cursor_hidden):
    return shift_decision(pressed, already_down, True, was_foreground, cursor_hidden) == "toggle"


def session_changes(previous, current):
    """Describe how the game list changed: restarted, closed or opened windows."""
    old = {game["id"]: game for game in previous}
    new = {game["id"]: game for game in current}
    events = []
    for key, game in old.items():
        if key not in new:
            replacement = next((other for other in current
                                if other["pid"] != game["pid"] and other["id"] not in old), None)
            events.append({"type": "restarted" if replacement else "closed", "id": key,
                           "pid": game["pid"], "version": game["version"]})
        elif new[key]["pid"] != game["pid"]:
            events.append({"type": "restarted", "id": key, "pid": new[key]["pid"],
                           "version": new[key]["version"]})
    for key, game in new.items():
        if key not in old and not any(event["type"] == "restarted" for event in events):
            events.append({"type": "opened", "id": key, "pid": game["pid"], "version": game["version"]})
    return events


def split_command_line(text):
    """Split a Windows command line into arguments (quotes only, no escapes)."""
    args, current, quoted, started = [], [], False, False
    for char in text:
        if char == '"':
            quoted, started = not quoted, True
        elif char.isspace() and not quoted:
            if started:
                args.append("".join(current))
                current, started = [], False
        else:
            current.append(char)
            started = True
    if started:
        args.append("".join(current))
    return args


def parse_command_line(text):
    """Read --gameDir and --version from a Minecraft Java process command line."""
    args = split_command_line(text or "")
    found = {}
    for index, arg in enumerate(args):
        for flag, key in (("--gameDir", "gameDir"), ("--version", "version")):
            if arg == flag and index + 1 < len(args):
                found[key] = args[index + 1]
            elif arg.startswith(flag + "="):
                found[key] = arg[len(flag) + 1:]
    return found
