import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outputs" / "RIMVISUALS-Interface"))
from minecraft_detect import is_game_class, is_java_image, parse_command_line, parse_title, release_parts, session_changes, shift_decision, should_toggle


class Titles(unittest.TestCase):
    def test_any_version(self):
        for title, version in [("Minecraft 1.21.11", "1.21.11"), ("Minecraft* 1.21.4 - Singleplayer", "1.21.4"),
                               ("Minecraft 1.8.9", "1.8.9"), ("Minecraft* 25w14a", "25w14a"),
                               ("Minecraft 1.21.5-pre1 - Multiplayer (3rd-party Server)", "1.21.5-pre1"),
                               ("Minecraft 1.20.1 (Forge)", "1.20.1")]:
            self.assertEqual(parse_title(title)["version"], version, title)

    def test_not_minecraft(self):
        for title in ["Minecraft Launcher", "Notepad", "", "Minecraft", "Minecraft Wiki - Chrome"]:
            self.assertIsNone(parse_title(title), title)

    def test_profile_and_singleplayer(self):
        self.assertTrue(parse_title("Minecraft* 1.21.11 - Singleplayer")["singleplayer"])
        self.assertTrue(parse_title("Minecraft 1.21.11 - Одиночная игра")["singleplayer"])
        server = parse_title("Minecraft* 1.21.11 - Multiplayer (3rd-party Server)")
        self.assertFalse(server["singleplayer"])
        self.assertEqual(server["profile"], "Multiplayer (3rd-party Server)")
        self.assertEqual(parse_title("Minecraft 1.21.11")["profile"], "")

    def test_java_image(self):
        self.assertTrue(is_java_image(r"C:\Program Files\Java\bin\javaw.exe"))
        self.assertTrue(is_java_image(""))
        self.assertFalse(is_java_image(r"C:\Windows\notepad.exe"))

    def test_release_parts(self):
        self.assertEqual(release_parts("1.21.11"), (1, 21, 11))
        self.assertEqual(release_parts("1.21"), (1, 21, 0))
        self.assertIsNone(release_parts("25w14a"))


class Shift(unittest.TestCase):
    def test_toggle_rules(self):
        self.assertTrue(should_toggle(True, False, True, True))
        self.assertFalse(should_toggle(True, True, True, True))    # held key
        self.assertFalse(should_toggle(True, False, False, True))  # other window
        self.assertFalse(should_toggle(True, False, True, False))  # chat/inventory: cursor shown
        self.assertFalse(should_toggle(False, False, True, True))


class Profile(unittest.TestCase):
    def test_command_line(self):
        cmd = r'"C:\Java\bin\javaw.exe" -Xmx4G --username Rim --version 1.21.11 --gameDir "D:\My Games\mc inst\.minecraft" --assetsDir x'
        self.assertEqual(parse_command_line(cmd), {"version": "1.21.11", "gameDir": r"D:\My Games\mc inst\.minecraft"})
        self.assertEqual(parse_command_line("java --gameDir=C:\\a")["gameDir"], "C:\\a")
        self.assertEqual(parse_command_line(""), {})

    def test_window_classes(self):
        for name in ("GLFW30", "LWJGL", "SunAwtFrame"):
            self.assertTrue(is_game_class(name))
        self.assertFalse(is_game_class("Notepad"))


class Decision(unittest.TestCase):
    def test_every_step_is_named(self):
        self.assertIsNone(shift_decision(False, False, True, True, True))
        self.assertEqual(shift_decision(True, True, True, True, True), "held")
        self.assertEqual(shift_decision(True, False, False, False, True), "no-game-window")
        self.assertEqual(shift_decision(True, False, True, False, True), "game-not-foreground")
        self.assertEqual(shift_decision(True, False, True, True, False), "cursor-visible")
        self.assertEqual(shift_decision(True, False, True, True, True), "toggle")


class Sessions(unittest.TestCase):
    a = {"id": "1", "pid": 10, "version": "1.21.11"}

    def test_restart(self):
        events = session_changes([self.a], [{"id": "2", "pid": 11, "version": "1.21.11"}])
        self.assertEqual([e["type"] for e in events], ["restarted"])
        same = session_changes([self.a], [{"id": "1", "pid": 12, "version": "1.21.11"}])
        self.assertEqual(same[0]["type"], "restarted")

    def test_closed_and_opened(self):
        self.assertEqual(session_changes([self.a], [])[0]["type"], "closed")
        self.assertEqual(session_changes([], [self.a])[0]["type"], "opened")
        self.assertEqual(session_changes([self.a], [self.a]), [])


if __name__ == "__main__":
    unittest.main()
