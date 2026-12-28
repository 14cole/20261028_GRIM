"""A person who drags something with the real mouse, for a program that waits while something is dragged.

    python mouse.py ANSWER X,Y X,Y [X,Y ...]        KEY=control|escape  HOLD=seconds at the last place  PICTURE=file

Presses the left button at the first place of the screen, goes over the others, waits at the last one, and lets go there. KEY=control holds
Ctrl all the time; KEY=escape presses Esc before the button is let go. With one place it is a click. Only for a machine that nobody works at.
"""
import ctypes
import os
import sys
import time
from pathlib import Path

if os.environ.get('GITHUB_ACTIONS') != 'true' or sys.platform != 'win32':
    sys.exit('Only for a Windows runner of GitHub: it moves the real mouse.')
answer, places = Path(sys.argv[1]), [tuple(map(float, each.split(','))) for each in sys.argv[2:]]
key, hold, picture = os.environ.get('KEY', ''), float(os.environ.get('HOLD', .5)), os.environ.get('PICTURE')
user = ctypes.WinDLL('user32')
user.SetProcessDPIAware()
app = None
if picture:
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication(sys.argv[:1])


def mouse(x, y, pressed=None):
    user.SetCursorPos(int(x), int(y))
    user.mouse_event(1, 0, 0, 0, 0)
    if pressed is not None:
        user.mouse_event(2 if pressed else 4, 0, 0, 0, 0)


answer.write_text('ready', encoding='utf-8')
time.sleep(.4)
if key == 'control':
    user.keybd_event(0x11, 0, 0, 0)
begin = places[0]
mouse(*begin); time.sleep(.2)
mouse(*begin, pressed=True); time.sleep(.15)
if len(places) > 1:
    here = begin
    for step in range(1, 9):                                    # Windows begins a drag after a few pixels
        here = begin[0] + 3 * step, begin[1] + step / 2
        mouse(*here); time.sleep(.03)
    for stop in places[1:]:
        for part in range(1, 16):
            mouse(here[0] + (stop[0] - here[0]) * part / 15, here[1] + (stop[1] - here[1]) * part / 15); time.sleep(.025)
        here = stop
        time.sleep(.2)
    end = time.time() + hold
    while time.time() < end:                                    # a hand is never still
        mouse(here[0] + (time.time() * 20 % 2 > 1), here[1]); time.sleep(.05)
    if picture:
        Path(picture).parent.mkdir(parents=True, exist_ok=True)
        app.primaryScreen().grabWindow(0).save(picture)
    if key == 'escape':
        user.keybd_event(0x1B, 0, 0, 0); user.keybd_event(0x1B, 0, 2, 0); time.sleep(.2)
mouse(*places[-1], pressed=False)
if key == 'control':
    user.keybd_event(0x11, 0, 2, 0)
time.sleep(.2)
answer.write_text('done', encoding='utf-8')
