"""Print the profile folder and version of a running Minecraft Java process as JSON."""

import json
import subprocess
import sys

from minecraft_detect import parse_command_line


def command_line(pid):
    script = f"(Get-CimInstance Win32_Process -Filter 'ProcessId={int(pid)}').CommandLine"
    done = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=3, creationflags=0x08000000)
    return done.stdout.strip()


if __name__ == "__main__":
    print(json.dumps(parse_command_line(command_line(sys.argv[1]))))
