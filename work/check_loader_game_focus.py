import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'outputs/RIMVISUALS-Interface'))
import game_focus


class LoaderGameFocus(unittest.TestCase):
    @patch.multiple(game_focus, is_window=lambda _: True, is_visible=lambda _: True,
                    window_pid=lambda _: 122, game_details=lambda _: {'version': '1.21.11'})
    def test_rejects_reused_handle_or_wrong_version(self):
        self.assertFalse(game_focus.selected_window(53, 123, '1.21.11'))
        self.assertFalse(game_focus.selected_window(53, 122, '1.21.4'))
        self.assertTrue(game_focus.selected_window(53, 122, '1.21.11'))

    @patch.object(game_focus, 'selected_window', return_value=True)
    @patch.object(game_focus, 'is_minimized', return_value=True)
    @patch.object(game_focus, 'restore_window')
    @patch.object(game_focus, 'set_foreground')
    @patch.object(game_focus, 'foreground_window', side_effect=[74, 53])
    def test_restores_and_confirms_specific_window(self, foreground, focus, restore, *_):
        self.assertTrue(game_focus.activate(53, 122, '1.21.11'))
        restore.assert_called_once_with(53, 9)
        focus.assert_called_once_with(53)

    @patch.object(game_focus, 'selected_window', return_value=False)
    @patch.object(game_focus, 'set_foreground')
    def test_does_not_focus_an_invalid_window(self, focus, _):
        self.assertFalse(game_focus.activate(53, 122, '1.21.11'))
        focus.assert_not_called()


if __name__ == '__main__':
    unittest.main()
