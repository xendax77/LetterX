"""Pure transliteration logic. No keyboard access, GUI, or disk I/O."""
from dataclasses import dataclass


def validate_rules(rules: dict) -> dict[str, str]:
    if not isinstance(rules, dict) or not rules or len(rules) > 500:
        raise ValueError("A profile needs between 1 and 500 rules.")
    for source, target in rules.items():
        if (not isinstance(source, str) or not 1 <= len(source) <= 16
                or source != source.lower()
                or any(c not in "abcdefghijklmnopqrstuvwxyzäöü'`~" for c in source)):
            raise ValueError(f"Invalid input sequence: {source!r}. Allowed: a–z, ä, ö, ü, ', `, ~ (lowercase).")
        if (not isinstance(target, str) or not 1 <= len(target) <= 8
                or not all(c.isalpha() and '\u0400' <= c <= '\u052f' for c in target)):
            raise ValueError(f"Invalid Cyrillic output for {source!r}.")
    return dict(rules)


class Transliterator:
    def __init__(self, rules: dict[str, str]):
        self.rules = validate_rules(rules)
        self.max_length = max(map(len, self.rules))
        self.characters = set(''.join(self.rules))

    def convert(self, text: str) -> str:
        result = []
        i = 0
        while i < len(text):
            for length in range(min(self.max_length, len(text) - i), 0, -1):
                source = text[i:i + length]
                target = self.rules.get(source.lower())
                if target is not None:
                    if source.isupper():
                        target = target.upper()
                    elif source[0].isupper():
                        target = target[0].upper() + target[1:]
                    result.append(target)
                    i += length
                    break
            else:
                result.append(text[i])
                i += 1
        return ''.join(result)


@dataclass(frozen=True)
class Edit:
    backspaces: int
    text: str


class Composition:
    """Replaces only the changed suffix; Backspace undoes one Latin keystroke.

    The adapter MUST reset on focus/caret changes and shortcuts. No context is
    read from other applications. A bounded current word exists only in RAM.
    """
    def __init__(self, transliterator: Transliterator):
        self.transliterator = transliterator
        self.reset()

    def reset(self):
        self.raw = ''
        self.rendered = ''

    def _change(self, raw: str) -> Edit:
        rendered = self.transliterator.convert(raw)
        common = 0
        for old, new in zip(self.rendered, rendered):
            if old != new:
                break
            common += 1
        edit = Edit(len(self.rendered) - common, rendered[common:])
        self.raw, self.rendered = raw, rendered
        return edit

    def feed(self, character: str) -> Edit | None:
        if len(character) != 1 or character.lower() not in self.transliterator.characters:
            self.reset()
            return None
        if len(self.raw) >= 128:
            self.reset()
        return self._change(self.raw + character)

    def backspace(self) -> Edit | None:
        return self._change(self.raw[:-1]) if self.raw else None
