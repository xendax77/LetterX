import json
from pathlib import Path
from string import Formatter
import unittest

from letterx.i18n import LANGUAGES, set_language, tr


class TranslationTests(unittest.TestCase):
    def tearDown(self):
        set_language('en')

    def test_all_twenty_catalogs_have_matching_keys_and_placeholders(self):
        folder = Path(__file__).resolve().parents[1] / 'letterx/locales'
        english = json.loads((folder / 'en.json').read_text(encoding='utf-8'))
        self.assertEqual(len(LANGUAGES), 20)
        for language in LANGUAGES:
            data = json.loads((folder / f'{language}.json').read_text(encoding='utf-8'))
            with self.subTest(language=language):
                self.assertEqual(set(data), set(english))
                for key, value in data.items():
                    self.assertTrue(value.strip())
                    fields = lambda s: {name for _, name, _, _ in Formatter().parse(s) if name}
                    self.assertEqual(fields(key), fields(value), key)

    def test_fallback_and_formatting(self):
        set_language('ru')
        self.assertEqual(tr('Activate'), 'Включить')
        self.assertIn('0.2.0', tr('Update available: {version}', version='0.2.0'))
        set_language('../missing')
        self.assertEqual(tr('Activate'), 'Activate')
