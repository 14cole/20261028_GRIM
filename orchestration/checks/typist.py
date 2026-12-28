"""A person at a file window of Windows, for scripts that open the real ones: types a name with the real keyboard and presses Enter.

    python typist.py TITLE TEXT ANSWER [PICTURE]

TITLE is that of the file window. TEXT is typed as soon as it stands in front, over whatever Windows has selected in its field; with "^"
before it everything in the field is selected first (Ctrl+A), and "=" takes what the field holds. ANSWER gets one line for each thing seen:
the text of the field, what was selected of it, and the windows that came next. A question of Windows whether to replace a file gets Yes.
Only for a machine that nobody works at, such as a GitHub runner: the keys go to whatever window is in front.
"""
import ctypes
import sys
import time
from ctypes import wintypes
from pathlib import Path

title, text, answer = sys.argv[1], sys.argv[2], Path(sys.argv[3])
picture = Path(sys.argv[4]) if len(sys.argv) > 4 else None
seen = []


def tell(*words):
    seen.append(' '.join(map(str, words)))
    answer.write_text('\n'.join(seen), encoding='utf-8')


class KeyInput(ctypes.Structure):
    _fields_ = [('wVk', wintypes.WORD), ('wScan', wintypes.WORD), ('dwFlags', wintypes.DWORD), ('time', wintypes.DWORD), ('extra', ctypes.c_size_t)]


class MouseInput(ctypes.Structure):
    _fields_ = [('dx', wintypes.LONG), ('dy', wintypes.LONG), ('data', wintypes.DWORD), ('flags', wintypes.DWORD), ('time', wintypes.DWORD), ('extra', ctypes.c_size_t)]


class OneOf(ctypes.Union):
    _fields_ = [('key', KeyInput), ('mouse', MouseInput)]


class Input(ctypes.Structure):
    _fields_ = [('type', wintypes.DWORD), ('of', OneOf)]


class ThreadInfo(ctypes.Structure):
    _fields_ = [('cbSize', wintypes.DWORD), ('flags', wintypes.DWORD), ('active', ctypes.c_void_p), ('focus', ctypes.c_void_p), ('capture', ctypes.c_void_p),
                ('menu', ctypes.c_void_p), ('moved', ctypes.c_void_p), ('caret', ctypes.c_void_p), ('place', wintypes.RECT)]


user = ctypes.WinDLL('user32')
user.GetForegroundWindow.restype = ctypes.c_void_p
user.GetWindowTextW.argtypes = user.GetClassNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
user.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
user.GetGUIThreadInfo.argtypes = [wintypes.DWORD, ctypes.POINTER(ThreadInfo)]
user.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_void_p]
user.SendMessageW.restype = ctypes.c_ssize_t
user.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
user.SendInput.argtypes = [ctypes.c_uint, ctypes.POINTER(Input), ctypes.c_int]
CONTROL, ALT, ENTER = 0x11, 0x12, 0x0D


def press(key, letter=None, up=False):
    one = Input(type=1)
    one.of.key = KeyInput(0 if letter else key, ord(letter) if letter else 0, (4 if letter else 0) | (2 if up else 0), 0, 0)
    user.SendInput(1, ctypes.byref(one), ctypes.sizeof(Input))
    time.sleep(.02)


def keys(*held):
    for key in held:
        press(key)
    for key in reversed(held):
        press(key, up=True)


def words_of(handle, call=user.GetWindowTextW):
    space = ctypes.create_unicode_buffer(512)
    call(handle, space, 512)
    return space.value


def in_front():
    handle = user.GetForegroundWindow()
    return handle, words_of(handle) if handle else ''


def field():
    """(what the box with the keyboard holds, the part of it that is selected, its class)"""
    info = ThreadInfo(cbSize=ctypes.sizeof(ThreadInfo))
    user.GetGUIThreadInfo(user.GetWindowThreadProcessId(user.GetForegroundWindow(), None), ctypes.byref(info))
    if not info.focus:
        return '', '', ''
    space = ctypes.create_unicode_buffer(1024)
    user.SendMessageW(info.focus, 0x0D, 1024, ctypes.cast(space, ctypes.c_void_p))
    chosen = user.SendMessageW(info.focus, 0xB0, 0, None) & 0xFFFFFFFF
    return space.value, space.value[chosen & 0xFFFF:chosen >> 16], words_of(info.focus, user.GetClassNameW)


app = None
if picture:
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication(sys.argv[:1])
tell('ready')
end = time.time() + 60
while time.time() < end and in_front()[1] != title:
    time.sleep(.05)
handle, name = in_front()
if name != title:
    tell('no window named', title, 'in front, but', repr(name))
    sys.exit(1)
for _attempt in range(20):                          # it fills itself
    time.sleep(.5)
    held, chosen, kind = field()
    if kind == 'Edit':
        break
tell(f'field {held!r}, selected {chosen!r}, {kind}')
if picture:
    picture.parent.mkdir(parents=True, exist_ok=True)
    app.primaryScreen().grabWindow(0).save(str(picture))
if text.startswith('^'):
    keys(CONTROL, 0x41)
if text != '=':
    for letter in text.removeprefix('^'):
        press(0, letter); press(0, letter, up=True)
    time.sleep(.5)
    tell(f'typed, the field now holds {field()[0]!r}')
keys(ENTER)
end, again = time.time() + 20, time.time() + 3
while time.time() < end:
    time.sleep(.3)
    now, name = in_front()
    if now == handle:
        if time.time() > again:                     # the window for a folder goes into it first
            tell(f'still open, the field holds {field()[0]!r}: Enter once more')
            again = time.time() + 3
            keys(ENTER)
        continue
    kind = words_of(now, user.GetClassNameW) if now else ''
    if kind != '#32770':                            # no window of Windows any more
        break
    tell(f'asked by Windows: {name!r}')
    keys(ALT, 0x59)
    time.sleep(1)
    if in_front()[0] == now:
        tell('it stays open'); keys(0x1B)
if in_front()[0] == handle:
    tell('the file window stays open'); user.PostMessageW(handle, 0x10, 0, 0)
tell('done')
