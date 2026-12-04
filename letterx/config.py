import json
import os
from pathlib import Path
import re
import sys
import tempfile

from .core import validate_rules


def data_directory() -> Path:
    # Opt-in portable storage next to the executable; otherwise user-local.
    executable_dir = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).parent.parent
    if (executable_dir / 'portable.flag').exists():
        return executable_dir / '.letterx-data'
    if sys.platform == 'win32':
        return Path(os.environ.get('APPDATA', Path.home() / 'AppData/Roaming')) / 'LetterX'
    if sys.platform == 'darwin':
        return Path.home() / 'Library/Application Support/LetterX'
    return Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'letterx'


def atomic_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    name = None
    try:
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, delete=False) as f:
            name = f.name
            json.dump(value, f, ensure_ascii=False, indent=2)
            f.write('\n')
        os.replace(name, path)
    finally:
        if name and Path(name).exists():
            Path(name).unlink()


def validate_profile(profile):
    if not isinstance(profile, dict):
        raise ValueError('The profile must be a JSON object.')
    if not isinstance(profile.get('id'), str) or not re.fullmatch(r'[a-z][a-z0-9_-]{0,39}', profile['id']):
        raise ValueError('Profile ID: 1–40 characters (a–z, 0–9, _ and -).')
    if not isinstance(profile.get('name'), str) or not 1 <= len(profile['name']) <= 80:
        raise ValueError('A profile needs a name (maximum 80 characters).')
    validate_rules(profile.get('rules'))
    alphabet = profile.get('alphabet', '')
    if not isinstance(alphabet, str):
        raise ValueError('The alphabet must be a string.')
    missing = set(alphabet.lower()) - set(''.join(profile['rules'].values()).lower())
    if missing:
        raise ValueError('Letters missing from profile: ' + ''.join(sorted(missing)))
    return profile


class Store:
    def __init__(self, directory: Path | None = None):
        self.directory = directory if directory is not None else data_directory()
        self.layouts = self.directory / 'layouts'

    def profiles(self):
        profiles = {}
        errors = []
        folders = [Path(__file__).parent / 'layouts']
        if getattr(sys, 'frozen', False):
            external = Path(sys.executable).parent
            if sys.platform == 'darwin':
                external = external.parent / 'Resources'
            folders.append(external / 'layouts')
        folders.append(self.layouts)
        for folder in folders:
            for path in sorted(folder.glob('*.json')):
                try:
                    profile = validate_profile(json.loads(path.read_text(encoding='utf-8')))
                    profiles[profile['id']] = profile
                except (OSError, ValueError, TypeError) as error:
                    errors.append(f'{path.name}: {error}')
        return profiles, errors

    def save_profile(self, profile):
        validate_profile(profile)
        atomic_json(self.layouts / (profile['id'] + '.json'), profile)

    def settings(self):
        path = self.directory / 'settings.json'
        if not path.exists():
            return {'profile': 'ru', 'hotkey': 'Ctrl+Shift+Alt', 'autostart': False}
        value = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(value, dict):
            raise ValueError('Invalid settings file.')
        if not isinstance(value.get('profile', 'ru'), str):
            raise ValueError('The profile ID must be text.')
        if not isinstance(value.get('hotkey', 'Ctrl+Shift+Alt'), str):
            raise ValueError('The shortcut must be text.')
        if not isinstance(value.get('autostart', False), bool):
            raise ValueError('Autostart must be true or false.')
        if not isinstance(value.get('language', 'en'), str):
            raise ValueError('Interface language must be a language code.')
        if not isinstance(value.get('check_updates', False), bool):
            raise ValueError('check_updates must be true or false.')
        return value

    def save_settings(self, settings):
        atomic_json(self.directory / 'settings.json', settings)
