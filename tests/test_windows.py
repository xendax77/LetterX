import ctypes
import sys
import unittest
from unittest.mock import patch

if sys.platform == 'win32':
    from letterx.platforms import windows as win


@unittest.skipUnless(sys.platform == 'win32', 'Windows-specific adapter')
class WindowsTests(unittest.TestCase):
    def setUp(self):
        self.states, self.errors = [], []
        self.backend = win.WindowsBackend({'s': 'с', 'h': 'х', 'sh': 'ш'},
                                          'Ctrl+Shift+Alt', self.states.append, self.errors.append)

    def event(self, vk):
        return win.KeyboardEvent(vkCode=vk)

    def test_hotkey_fires_once_until_released(self):
        self.backend._handle(self.event(0xA2), True)
        self.backend._handle(self.event(0xA0), True)
        self.assertTrue(self.backend._handle(self.event(0xA4), True))
        self.backend._handle(self.event(0xA4), True)
        self.assertEqual(self.states, [True])
        self.assertTrue(self.backend._handle(self.event(0xA4), False))
        self.backend._handle(self.event(0xA4), True)
        self.assertEqual(self.states, [True, False])

    def test_unicode_input_abi_and_encoding(self):
        self.assertEqual(ctypes.sizeof(win.Input), 40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28)
        captured = []

        def capture(count, array, size):
            captured.extend((item.ki.wVk, item.ki.wScan, item.ki.dwFlags) for item in array)
            return count

        with patch.object(win.user32, 'SendInput', side_effect=capture):
            win.send_edit(win.Composition(win.Transliterator({'sh': 'ш'})).feed('s'))
            win.send_edit(type('Edit', (), {'backspaces': 1, 'text': 'щ'})())
        self.assertEqual(captured[-4:], [(8, 0, 0), (8, 0, 2), (0, ord('щ'), 4), (0, ord('щ'), 6)])

    def test_injected_input_is_not_processed_again(self):
        event = win.KeyboardEvent(vkCode=ord('A'), flags=0x10)
        with patch.object(win.user32, 'CallNextHookEx', return_value=42):
            self.assertEqual(self.backend._keyboard(0, 0x100, ctypes.addressof(event)), 42)
        self.assertEqual(self.backend.pressed, set())

    def test_blocked_injection_raises_error(self):
        with patch.object(win.user32, 'SendInput', return_value=0):
            with self.assertRaises(OSError):
                win.send_edit(type('Edit', (), {'backspaces': 0, 'text': 'я'})())

    def test_mouse_selection_clears_composition(self):
        self.backend.engine.feed('s')
        with patch.object(win.user32, 'CallNextHookEx', return_value=0):
            self.backend._mouse(0, 0x201, 0)
        self.assertEqual(self.backend.engine.raw, '')
