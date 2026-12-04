"""User-level autostart, changed only when the user saves preferences."""
import os
from pathlib import Path
import plistlib
import subprocess
import sys


def launch_command() -> list[str]:
    if getattr(sys, 'frozen', False):
        return [sys.executable, '--minimized']
    executable = Path(sys.executable)
    if sys.platform == 'win32' and executable.with_name('pythonw.exe').exists():
        executable = executable.with_name('pythonw.exe')
    return [str(executable), str(Path(__file__).resolve().parents[2] / 'launcher.py'), '--minimized']


def set_enabled(enabled: bool):
    command = launch_command()
    if sys.platform == 'win32':
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Run') as key:
            if enabled:
                winreg.SetValueEx(key, 'LetterX', 0, winreg.REG_SZ, subprocess.list2cmdline(command))
            else:
                try:
                    winreg.DeleteValue(key, 'LetterX')
                except FileNotFoundError:
                    pass
    elif sys.platform == 'darwin':
        path = Path.home() / 'Library/LaunchAgents/org.letterx.app.plist'
        if enabled:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(plistlib.dumps({'Label': 'org.letterx.app', 'ProgramArguments': command,
                                            'RunAtLoad': True}))
        else:
            path.unlink(missing_ok=True)
    else:
        path = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'autostart/letterx.desktop'
        if enabled:
            def quote(arg):
                # Desktop Entry Exec escaping, including field-code percent signs.
                return '"' + ''.join('\\' + c if c in '\\"`$' else '%%' if c == '%' else c for c in arg) + '"'
            path.parent.mkdir(parents=True, exist_ok=True)
            line = ' '.join(map(quote, command)).replace('\\', '\\\\')
            path.write_text('[Desktop Entry]\nType=Application\nName=LetterX\nExec=' + line + '\nTerminal=false\n', encoding='utf-8')
        else:
            path.unlink(missing_ok=True)
