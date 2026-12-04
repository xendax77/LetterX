import json
from pathlib import Path
import unittest

from letterx.core import Composition, Edit, Transliterator, validate_rules
from letterx.config import validate_profile

LAYOUTS = Path(__file__).resolve().parents[1] / 'letterx/layouts'


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.rules = json.loads((LAYOUTS / 'ru.json').read_text(encoding='utf-8'))['rules']
        self.engine = Transliterator(self.rules)

    def test_phrase_and_case(self):
        self.assertEqual(self.engine.convert('Privet, MIR! Ya i ja. Zh SHCH'), 'Привет, МИР! Я и я. Ж Щ')

    def test_longest_match(self):
        self.assertEqual(self.engine.convert('shch sh ch sch'), 'щ ш ч щ')

    def test_umlauts_and_uppercase_in_live_composition(self):
        engine = Transliterator(self.rules | {'ä': 'я', 'ö': 'ё', 'ü': 'ю', 'äu': 'э'})
        self.assertEqual(engine.convert('ä Ä ö Ö ü Ü äu'), 'я Я ё Ё ю Ю э')
        composition = Composition(engine)
        self.assertEqual(composition.feed('Ä'), Edit(0, 'Я'))
        self.assertEqual(composition.feed('u'), Edit(1, 'Э'))
        self.assertEqual(composition.backspace(), Edit(1, 'Я'))

    def test_aliases_and_signs(self):
        self.assertEqual(self.engine.convert("yo jo yu ju ya ja ' '' eh y"), 'ё ё ю ю я я ь ъ э ы')

    def test_unmapped_unicode_and_punctuation(self):
        self.assertEqual(self.engine.convert('Привет 👋 123! Ä'), 'Привет 👋 123! Ä')

    def test_incremental_rewrites_match_batch(self):
        for word in ('shchuka', 'SHCHUKA', 'Ya', 'zhurnal', "pod''ezd", 'yazyk'):
            composition = Composition(self.engine)
            actual = ''
            for char in word:
                edit = composition.feed(char)
                actual = actual[:len(actual) - edit.backspaces] + edit.text
            self.assertEqual(actual, self.engine.convert(word))

    def test_backspace_undoes_latin_keystroke(self):
        composition = Composition(self.engine)
        self.assertEqual(composition.feed('s'), Edit(0, 'с'))
        self.assertEqual(composition.feed('h'), Edit(1, 'ш'))
        self.assertEqual(composition.backspace(), Edit(1, 'с'))
        self.assertEqual(composition.backspace(), Edit(1, ''))
        self.assertIsNone(composition.backspace())

    def test_boundary_does_not_rewrite_old_word(self):
        composition = Composition(self.engine)
        composition.feed('s')
        self.assertIsNone(composition.feed(' '))
        self.assertEqual(composition.feed('h'), Edit(0, 'х'))

    def test_all_profiles_cover_declared_alphabet(self):
        files = list(LAYOUTS.glob('*.json'))
        self.assertEqual(len(files), 10)
        for file in files:
            with self.subTest(profile=file.name):
                profile = validate_profile(json.loads(file.read_text(encoding='utf-8')))
                engine = Transliterator(profile['rules'])
                for source, target in profile['rules'].items():
                    self.assertEqual(engine.convert(source), target)
                self.assertEqual(set(profile['alphabet']), set(''.join(profile['rules'].values())))

    def test_invalid_rules_rejected(self):
        for rules in ({}, {'Ya': 'я'}, {'a': ''}, {'a': 'latin'}, {' ': 'я'}, {'a': '\n'}, {'a': 12}):
            with self.subTest(rules=rules), self.assertRaises(ValueError):
                validate_rules(rules)


if __name__ == '__main__':
    unittest.main()
