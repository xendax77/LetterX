import json
from pathlib import Path
import tempfile
import unittest

from letterx.config import Store, validate_profile
from letterx.hotkey import parse_hotkey


class ConfigTests(unittest.TestCase):
    def test_settings_and_profile_roundtrip(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory))
            self.assertEqual(store.settings()['profile'], 'ru')
            value = {'profile': 'custom', 'hotkey': 'Ctrl+Shift+F9', 'autostart': False}
            store.save_settings(value)
            self.assertEqual(store.settings(), value)
            profile = {'id': 'custom', 'name': 'Eigenes Profil', 'alphabet': 'я', 'rules': {'ya': 'я'}}
            store.save_profile(profile)
            self.assertEqual(store.profiles()[0]['custom'], profile)

    def test_broken_override_preserves_default_and_reports_error(self):
        with tempfile.TemporaryDirectory() as directory:
            store = Store(Path(directory))
            store.layouts.mkdir()
            (store.layouts / 'ru.json').write_text('{broken', encoding='utf-8')
            profiles, errors = store.profiles()
            self.assertIn('ru', profiles)
            self.assertEqual(len(errors), 1)

    def test_profile_cannot_escape_directory(self):
        with self.assertRaises(ValueError):
            validate_profile({'id': '../escape', 'name': 'No', 'rules': {'a': 'а'}})

    def test_missing_alphabet_letter_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_profile({'id': 'x', 'name': 'Incomplete', 'alphabet': 'аб', 'rules': {'a': 'а'}})

    def test_shortcut_validation(self):
        self.assertEqual(parse_hotkey('Ctrl + Shift + Alt'), frozenset({'ctrl', 'shift', 'alt'}))
        self.assertIn('f9', parse_hotkey('Ctrl+Shift+F9'))
        for text in ('A', 'Ctrl+A', 'Ctrl+Ctrl+Shift', 'Ctrl+Shift+', 'Ctrl+Shift+F99'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_hotkey(text)
