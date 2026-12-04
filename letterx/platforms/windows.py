"""Windows 10+ input adapter using a dedicated low-level hook thread.

No clipboard usage, no input log, no administrator privileges. Injected input
is ignored. Replacements use Unicode SendInput and never read target text.
"""
import ctypes as C
from ctypes import wintypes as W
import threading
import time

from ..core import Composition, Transliterator
from ..hotkey import parse_hotkey

user32 = C.WinDLL('user32', use_last_error=True)
kernel32 = C.WinDLL('kernel32', use_last_error=True)
LRESULT = C.c_ssize_t
HOOKPROC = C.WINFUNCTYPE(LRESULT, C.c_int, W.WPARAM, W.LPARAM)
ULONG_PTR = C.c_size_t


class KeyboardEvent(C.Structure):
    _fields_ = [('vkCode', W.DWORD), ('scanCode', W.DWORD), ('flags', W.DWORD),
                ('time', W.DWORD), ('dwExtraInfo', ULONG_PTR)]


class KeyboardInput(C.Structure):
    _fields_ = [('wVk', W.WORD), ('wScan', W.WORD), ('dwFlags', W.DWORD),
                ('time', W.DWORD), ('dwExtraInfo', ULONG_PTR)]


class MouseInput(C.Structure):
    _fields_ = [('dx', W.LONG), ('dy', W.LONG), ('mouseData', W.DWORD),
                ('dwFlags', W.DWORD), ('time', W.DWORD), ('dwExtraInfo', ULONG_PTR)]


class InputUnion(C.Union):
    _fields_ = [('ki', KeyboardInput), ('mi', MouseInput)]


class Input(C.Structure):
    _anonymous_ = ('value',)
    _fields_ = [('type', W.DWORD), ('value', InputUnion)]


class GuiThreadInfo(C.Structure):
    _fields_ = [('cbSize', W.DWORD), ('flags', W.DWORD), ('hwndActive', W.HWND),
                ('hwndFocus', W.HWND), ('hwndCapture', W.HWND), ('hwndMenuOwner', W.HWND),
                ('hwndMoveSize', W.HWND), ('hwndCaret', W.HWND), ('rcCaret', W.RECT)]


def signature(dll, name, args, result):
    function = getattr(dll, name)
    function.argtypes, function.restype = args, result
    return function


signature(user32, 'SetWindowsHookExW', [C.c_int, HOOKPROC, W.HINSTANCE, W.DWORD], W.HANDLE)
signature(user32, 'CallNextHookEx', [W.HANDLE, C.c_int, W.WPARAM, W.LPARAM], LRESULT)
signature(user32, 'UnhookWindowsHookEx', [W.HANDLE], W.BOOL)
signature(user32, 'GetMessageW', [C.POINTER(W.MSG), W.HWND, W.UINT, W.UINT], W.BOOL)
signature(user32, 'PeekMessageW', [C.POINTER(W.MSG), W.HWND, W.UINT, W.UINT, W.UINT], W.BOOL)
signature(user32, 'TranslateMessage', [C.POINTER(W.MSG)], W.BOOL)
signature(user32, 'DispatchMessageW', [C.POINTER(W.MSG)], LRESULT)
signature(user32, 'PostThreadMessageW', [W.DWORD, W.UINT, W.WPARAM, W.LPARAM], W.BOOL)
signature(user32, 'GetForegroundWindow', [], W.HWND)
signature(user32, 'GetWindowThreadProcessId', [W.HWND, C.POINTER(W.DWORD)], W.DWORD)
signature(user32, 'GetKeyboardLayout', [W.DWORD], W.HANDLE)
signature(user32, 'GetAsyncKeyState', [C.c_int], W.SHORT)
signature(user32, 'GetKeyState', [C.c_int], W.SHORT)
signature(user32, 'ToUnicodeEx', [W.UINT, W.UINT, C.POINTER(W.BYTE), W.LPWSTR, C.c_int, W.UINT, W.HANDLE], C.c_int)
signature(user32, 'SendInput', [W.UINT, C.POINTER(Input), C.c_int], W.UINT)
signature(user32, 'GetGUIThreadInfo', [W.DWORD, C.POINTER(GuiThreadInfo)], W.BOOL)
signature(user32, 'GetClassNameW', [W.HWND, W.LPWSTR, C.c_int], C.c_int)
signature(user32, 'GetWindowLongW', [W.HWND, C.c_int], W.LONG)
signature(kernel32, 'GetCurrentThreadId', [], W.DWORD)
signature(kernel32, 'GetModuleHandleW', [W.LPCWSTR], W.HMODULE)
signature(kernel32, 'GetCurrentProcessId', [], W.DWORD)

MODIFIER_KEYS = {0x10: 'shift', 0xA0: 'shift', 0xA1: 'shift',
                 0x11: 'ctrl', 0xA2: 'ctrl', 0xA3: 'ctrl',
                 0x12: 'alt', 0xA4: 'alt', 0xA5: 'alt'}


def key_name(vk):
    if vk in MODIFIER_KEYS:
        return MODIFIER_KEYS[vk]
    if 0x41 <= vk <= 0x5A:
        return chr(vk).lower()
    if 0x70 <= vk <= 0x7B:
        return f'f{vk - 0x6F}'
    return f'vk{vk}'


def send_edit(edit):
    events = []
    for _ in range(edit.backspaces):
        events.extend([Input(type=1, ki=KeyboardInput(wVk=8)),
                       Input(type=1, ki=KeyboardInput(wVk=8, dwFlags=2))])
    encoded = edit.text.encode('utf-16-le')
    for index in range(0, len(encoded), 2):
        unit = int.from_bytes(encoded[index:index + 2], 'little')
        events.extend([Input(type=1, ki=KeyboardInput(wScan=unit, dwFlags=4)),
                       Input(type=1, ki=KeyboardInput(wScan=unit, dwFlags=6))])
    if events:
        array = (Input * len(events))(*events)
        if user32.SendInput(len(events), array, C.sizeof(Input)) != len(events):
            raise OSError('Windows blocked text input. LetterX was paused. '
                          'Elevated applications are not supported without administrator privileges.')


class WindowsBackend:
    available = True
    reason = ''

    def __init__(self, rules, hotkey, on_state, on_error):
        self.lock = threading.RLock()
        self.on_state, self.on_error = on_state, on_error
        self.active = False
        self.thread = None
        self.thread_id = None
        self.ready = threading.Event()
        self.error = None
        self.pressed = set()
        self.suppressed = set()
        self.latched = False
        self.context = None
        self.last_input = 0
        self.configure(rules, hotkey)

    def configure(self, rules, hotkey):
        engine = Composition(Transliterator(rules))
        shortcut = parse_hotkey(hotkey)
        with self.lock:
            self.engine, self.hotkey = engine, shortcut
            self.latched = False

    def set_active(self, active):
        with self.lock:
            self.active = active
            self.engine.reset()
        self.on_state(active)

    def start(self):
        self.thread = threading.Thread(target=self._run, name='LetterX-input', daemon=True)
        self.thread.start()
        if not self.ready.wait(5):
            raise RuntimeError('The Windows keyboard adapter is not responding.')
        if self.error:
            raise self.error

    def stop(self):
        if self.thread_id:
            user32.PostThreadMessageW(self.thread_id, 0x12, 0, 0)
        if self.thread and self.thread is not threading.current_thread():
            self.thread.join(timeout=3)

    def _run(self):
        keyboard_hook = mouse_hook = None
        try:
            self.thread_id = kernel32.GetCurrentThreadId()
            msg = W.MSG()
            user32.PeekMessageW(C.byref(msg), None, 0, 0, 0)
            self.keyboard_callback = HOOKPROC(self._keyboard)
            self.mouse_callback = HOOKPROC(self._mouse)
            module = kernel32.GetModuleHandleW(None)
            keyboard_hook = user32.SetWindowsHookExW(13, self.keyboard_callback, module, 0)
            mouse_hook = user32.SetWindowsHookExW(14, self.mouse_callback, module, 0)
            if not keyboard_hook or not mouse_hook:
                raise C.WinError(C.get_last_error())
            self.ready.set()
            while True:
                result = user32.GetMessageW(C.byref(msg), None, 0, 0)
                if result == 0:
                    break
                if result == -1:
                    raise C.WinError(C.get_last_error())
                user32.TranslateMessage(C.byref(msg))
                user32.DispatchMessageW(C.byref(msg))
        except Exception as error:
            self.error = error
            self.set_active(False)
            self.on_error(str(error))
        finally:
            for hook in (keyboard_hook, mouse_hook):
                if hook:
                    user32.UnhookWindowsHookEx(hook)
            self.ready.set()

    def _mouse(self, code, message, data):
        # Mouse buttons and wheels may change selection, focus or document.
        if code >= 0 and message != 0x200:
            with self.lock:
                self.engine.reset()
        return user32.CallNextHookEx(None, code, message, data)

    def _keyboard(self, code, message, data):
        if code < 0:
            return user32.CallNextHookEx(None, code, message, data)
        event = C.cast(data, C.POINTER(KeyboardEvent)).contents
        if event.flags & 0x10:  # Never recursively transliterate synthetic input.
            return user32.CallNextHookEx(None, code, message, data)
        try:
            with self.lock:
                if self._handle(event, message in (0x100, 0x104)):
                    return 1
        except Exception as error:
            self.set_active(False)
            self.on_error(str(error))
        return user32.CallNextHookEx(None, code, message, data)

    def _handle(self, event, down):
        vk = event.vkCode
        if not down:
            self.pressed.discard(vk)
            if not self.hotkey.issubset({key_name(key) for key in self.pressed}):
                self.latched = False
            if vk in self.suppressed:
                self.suppressed.discard(vk)
                return True
            return False
        self.pressed.add(vk)
        names = {key_name(key) for key in self.pressed}
        if names == self.hotkey:
            if not self.latched:
                self.latched = True
                self.set_active(not self.active)
            self.suppressed.add(vk)
            return True
        if not self.active:
            return False
        if names & {'ctrl', 'alt', 'vk91', 'vk92'}:
            self.engine.reset()
            return False
        if vk in MODIFIER_KEYS:
            return False

        foreground = user32.GetForegroundWindow()
        process = W.DWORD()
        thread = user32.GetWindowThreadProcessId(foreground, C.byref(process))
        info = GuiThreadInfo(cbSize=C.sizeof(GuiThreadInfo))
        user32.GetGUIThreadInfo(thread, C.byref(info))
        context = (foreground, info.hwndFocus)
        now = time.monotonic()
        if context != self.context or now - self.last_input > 8:
            self.engine.reset()
        self.context, self.last_input = context, now
        # Settings/editor are deliberately excluded from global interception.
        if process.value == kernel32.GetCurrentProcessId():
            self.engine.reset()
            return False
        # Native password Edit controls; custom/browser fields aren't detectable here.
        classname = C.create_unicode_buffer(128)
        user32.GetClassNameW(info.hwndFocus, classname, len(classname))
        if classname.value.lower() == 'edit' and user32.GetWindowLongW(info.hwndFocus, -16) & 0x20:
            self.engine.reset()
            return False

        if vk == 8:
            if 'shift' in names:
                self.engine.reset()
                return False
            edit = self.engine.backspace()
        else:
            state = (W.BYTE * 256)()
            for key in self.pressed:
                state[key] = 0x80
            for generic, name in ((0x10, 'shift'), (0x11, 'ctrl'), (0x12, 'alt')):
                state[generic] = 0x80 if name in names else 0
            state[0x14] = user32.GetKeyState(0x14) & 1
            text = C.create_unicode_buffer(8)
            count = user32.ToUnicodeEx(vk, event.scanCode, state, text, len(text), 4,
                                       user32.GetKeyboardLayout(thread))
            if count != 1:
                self.engine.reset()
                return False
            edit = self.engine.feed(text.value)
        if edit is None:
            return False
        send_edit(edit)
        self.suppressed.add(vk)
        return True
