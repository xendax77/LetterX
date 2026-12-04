MODIFIERS = {'ctrl', 'shift', 'alt'}


def parse_hotkey(text: str) -> frozenset[str]:
    parts = [part.strip().lower() for part in text.split('+')]
    if len(parts) != len(set(parts)) or any(not part for part in parts):
        raise ValueError('Shortcut contains empty or duplicate keys.')
    keys = set(parts)
    ordinary = keys - MODIFIERS
    if len(keys & MODIFIERS) < 2 or len(ordinary) > 1:
        raise ValueError('Use at least two modifiers (Ctrl, Shift, Alt), optionally one key A–Z or F1–F12.')
    if ordinary:
        key = next(iter(ordinary))
        if not (len(key) == 1 and 'a' <= key <= 'z') and key not in {f'f{i}' for i in range(1, 13)}:
            raise ValueError('The additional key must be A–Z or F1–F12.')
    return frozenset(keys)
