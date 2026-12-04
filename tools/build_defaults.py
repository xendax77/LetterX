"""Rebuild bundled, editable starter layouts. These are practical conventions,
not claims of compliance with national romanization standards.
"""
import json
from pathlib import Path

BASE = dict(zip('abvgdezijklmnoprstuf', 'абвгдезийклмнопрстуф'))
BASE.update({'zh': 'ж', 'kh': 'х', 'h': 'х', 'ts': 'ц', 'ch': 'ч', 'sh': 'ш'})
RUSSIAN = BASE | {'yo': 'ё', 'jo': 'ё', 'shch': 'щ', 'sch': 'щ', "''": 'ъ',
                 'y': 'ы', "'": 'ь', 'eh': 'э', 'yu': 'ю', 'ju': 'ю', 'ya': 'я', 'ja': 'я'}


def without(rules, letters):
    return {key: value for key, value in rules.items() if value not in letters}


PROFILES = [
    ('ru', 'Russisch · Русский', 'абвгдеёжзийклмнопрстуфхцчшщъыьэюя', RUSSIAN),
    ('uk', 'Ukrainisch · Українська', 'абвгґдеєжзиіїйклмнопрстуфхцчшщьюя',
     without(RUSSIAN, 'ёъыэ') | {'h': 'г', 'g': 'ґ', 'i': 'і', 'y': 'и', 'yi': 'ї',
                               'ji': 'ї', 'ye': 'є', 'je': 'є'}),
    ('be', 'Belarussisch · Беларуская', 'абвгдеёжзійклмнопрстуўфхцчшыьэюя',
     without(RUSSIAN, 'ищъ') | {'i': 'і', 'w': 'ў', 'h': 'г'}),
    ('bg', 'Bulgarisch · Български', 'абвгдежзийклмнопрстуфхцчшщъьюя',
     without(RUSSIAN, 'ёыэ') | {'sht': 'щ'}),
    ('mk', 'Mazedonisch · Македонски', 'абвгдѓежзѕијклљмнњопрстќуфхцчџш',
     without(BASE, 'й') | {'j': 'ј', 'gj': 'ѓ', 'dz': 'ѕ', 'lj': 'љ', 'nj': 'њ',
                         'kj': 'ќ', 'dzh': 'џ', 'c': 'ц'}),
    ('sr', 'Serbisch · Српски', 'абвгдђежзијклљмнњопрстћуфхцчџш',
     without(BASE, 'й') | {'j': 'ј', 'dj': 'ђ', 'lj': 'љ', 'nj': 'њ', 'cj': 'ћ',
                         'dzh': 'џ', 'c': 'ц'}),
    ('kk', 'Kasachisch · Қазақша', 'аәбвгғдеёжзийкқлмнңоөпрстуұүфхһцчшщъыіьэюя',
     RUSSIAN | {'ae': 'ә', 'gh': 'ғ', 'q': 'қ', 'ng': 'ң', 'oe': 'ө', 'uu': 'ұ',
                'ue': 'ү', 'hh': 'һ', 'ii': 'і'}),
    ('ky', 'Kirgisisch · Кыргызча', 'абвгдеёжзийклмнңоөпрстуүфхцчшщъыьэюя',
     RUSSIAN | {'ng': 'ң', 'oe': 'ө', 'ue': 'ү'}),
    ('tg', 'Tadschikisch · Тоҷикӣ', 'абвгғдеёжзиӣйкқлмнопрстуӯфхҳчҷшъэюя',
     without(RUSSIAN, 'цщыь') | {'gh': 'ғ', 'ii': 'ӣ', 'q': 'қ', 'uu': 'ӯ', 'hh': 'ҳ', 'j': 'ҷ', 'jj': 'й'}),
    ('mn', 'Mongolisch · Монгол', 'абвгдеёжзийклмноөпрстуүфхцчшщъыьэюя',
     RUSSIAN | {'oe': 'ө', 'ue': 'ү'}),
]


if __name__ == '__main__':
    directory = Path(__file__).resolve().parents[1] / 'letterx/layouts'
    directory.mkdir(exist_ok=True)
    for code, name, alphabet, rules in PROFILES:
        value = {'id': code, 'name': name, 'alphabet': alphabet,
                 'description': 'Editierbares Startprofil; keine genormte Transliteration. Sprachliche Prüfung durch Muttersprachler ausstehend.',
                 'rules': rules}
        (directory / f'{code}.json').write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
