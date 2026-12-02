import contextlib, io, os, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
import start_loader  # noqa: E402


def fake_electron(folder, complete=True):
    folder.mkdir(parents=True)
    (folder / "electron.exe").write_bytes(b"MZ")
    for name in start_loader.RUNTIME_FILES[: None if complete else 1]:
        (folder / name).write_bytes(b"x")
    return folder / "electron.exe"


def run(*argv, env=None):
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.object(sys, "platform", "win32"), mock.patch.object(sys, "argv", ["start_loader.py", *argv]), \
            mock.patch.dict(os.environ, env or {}), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = start_loader.main()
        except SystemExit as exit_:
            code = exit_.code
    return code, out.getvalue(), err.getvalue()


class StartLoader(unittest.TestCase):
    def test_check_ok_from_path_with_spaces(self):
        with tempfile.TemporaryDirectory(prefix="Мой RIM VISUALS ") as tmp:
            exe = fake_electron(Path(tmp) / "Electron папка")
            code, out, err = run("--check", "--electron", str(exe), env={"APPDATA": tmp})
            self.assertEqual(code, 0, err)
            self.assertIn("готов", out)

    def test_missing_electron_is_explained(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(start_loader, "ROOT", Path(tmp)), \
                mock.patch.object(start_loader, "APP", Path(tmp) / "none"):
            with self.assertRaises(ValueError) as error:
                start_loader.find_runtime(None, {}, {})
            self.assertIn("Не найден компонент: Electron", str(error.exception))
            self.assertIn("runtime", str(error.exception))

    def test_incomplete_electron_names_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = fake_electron(Path(tmp) / "e", complete=False)
            with self.assertRaises(ValueError) as error:
                start_loader.find_runtime(str(exe), {}, {})
            self.assertIn("ffmpeg.dll", str(error.exception))

    def test_wrong_path(self):
        code, _, err = run("--check", "--electron", "/no/such/electron.exe", env={"APPDATA": "/tmp"})
        self.assertEqual(code, 2)
        self.assertIn("Не найден компонент", err)

    def test_required_files_exist_in_repo(self):
        self.assertEqual(start_loader.missing_files(), [])

    def test_non_windows_message(self):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "argv", ["start_loader.py", "--check"]), contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit):
                start_loader.main()
        self.assertIn("Windows", err.getvalue())

    def test_cmd_quotes_script_path(self):
        text = (ROOT / "Start RIMVISUALS.cmd").read_bytes().decode("utf-8")
        self.assertIn('"%~dp0start_loader.py"', text)
        self.assertIn('cd /d "%~dp0"', text)
        self.assertNotIn("%~dp0start_loader.py ", text.replace('"%~dp0start_loader.py"', ""))


if __name__ == "__main__":
    unittest.main()
