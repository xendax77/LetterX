"""Platform adapters expose start/stop/configure/set_active and callbacks.

Callbacks may run on an OS thread; the UI bridges them through Qt signals.
"""
import sys


def create_backend(rules, hotkey, on_state, on_error):
    if sys.platform == 'win32':
        from .windows import WindowsBackend
        return WindowsBackend(rules, hotkey, on_state, on_error)
    return UnavailableBackend()


class UnavailableBackend:
    available = False
    reason = 'System-wide input is currently available on Windows only.'

    def start(self):
        pass

    def stop(self):
        pass

    def configure(self, rules, hotkey):
        pass

    def set_active(self, active):
        pass
