"""UPD-078: the real color window, answered as a person does: OK with another color, and Cancel.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-078/real_color_window.py

If Qt shows its own window, a timer enters the color in its field "HTML" and clicks the button. If Windows shows one of its own, a thread enters red, green
and blue there and presses the button, with ordinary window messages.
"""
import os
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-073'), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QColorDialog, QDialogButtonBox, QLineEdit
from hand import browse, coat, looks, pause, read
from window import app, open_window, settle, work
from tests.test_assembly_surface_files import CORNERS, QUADS, write_exodus

SIDES, wrong, said = [*QUADS, [4, 5, 6, 7]], 0, []
write_exodus(work / 'two.exo', (CORNERS - .5) * [.4, 1., .2], [(1, 'SHELL4', np.array([SIDES[k] for k in (0, 1, 2)])), (2, 'SHELL4', np.array([SIDES[k] for k in (3, 4, 5)]))], ['hull', 'nose'])
(work / 'ram.csv').write_text('frequency_hz,resistance_ohm,reactance_ohm\n1e9,100,140\n9e9,140,160\n')


def say(right, text):
    global wrong
    wrong += not right
    print('right' if right else 'WRONG', text, flush=True)


def answer_windows(color, button):
    """Find the color window of this process, fill in its three fields for red, green and blue, and press OK (1) or Cancel (2)."""
    import ctypes
    from ctypes import wintypes
    user = ctypes.windll.user32
    found, names = [], []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def look(handle, _):
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(handle, ctypes.byref(owner))
        name = ctypes.create_unicode_buffer(100); user.GetClassNameW(handle, name, 100)
        if owner.value == os.getpid() and name.value == '#32770' and user.IsWindowVisible(handle):
            title = ctypes.create_unicode_buffer(200); user.GetWindowTextW(handle, title, 200)
            found.append(handle); names.append(title.value)
        return True

    end = time.monotonic() + 20
    while not found and waiting[0] and time.monotonic() < end:
        time.sleep(.2); user.EnumWindows(look, 0)
    if not found:
        return
    waiting[0] = False
    said.append(f'the window of Windows, {names}')
    time.sleep(.5)
    if color:                                                           # COLOR_RED, COLOR_GREEN, COLOR_BLUE of the color window
        for field, value in zip((706, 707, 708), color):
            user.SendDlgItemMessageW(found[0], field, 0x000C, 0, ctypes.c_wchar_p(str(value)))
            time.sleep(.1)
    user.PostMessageW(found[0], 0x0111, button, 0)


def answer_qt(color, button, tries=0):
    """The window of Qt: the color as text in the field HTML, then a click on the button."""
    window = next((w for w in QApplication.topLevelWidgets() if isinstance(w, QColorDialog) and w.isVisible() and not w.testAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)), None)
    if window is None:
        if tries < 60 and waiting[0]:
            QTimer.singleShot(200, lambda: answer_qt(color, button, tries + 1))
        return
    waiting[0] = False
    said.append(f'the window of Qt, "{window.windowTitle()}", {window.width()} x {window.height()}')
    if color:
        field = next(e for e in window.findChildren(QLineEdit) if e.text().startswith('#') and e.isVisible())
        field.selectAll(); QTest.keyClicks(field, QColor(*color).name())
        said.append(f'typed {field.text()}, current {window.currentColor().name()}')
    box = window.findChild(QDialogButtonBox)
    QTest.mouseClick(box.button(QDialogButtonBox.StandardButton.Ok if button == 1 else QDialogButtonBox.StandardButton.Cancel), Qt.MouseButton.LeftButton)


waiting = [False]


def late():
    if waiting[0]:
        print('WRONG no color window that this script knows was found in 25 seconds:', [(type(w).__name__, w.windowTitle(), w.isVisible()) for w in QApplication.topLevelWidgets() if w.isVisible()], said, flush=True)
        os._exit(1)


def click(page, key, color, button):
    said.clear(); waiting[0] = True
    if os.name == 'nt' and QApplication.platformName() == 'windows':
        threading.Thread(target=answer_windows, args=(color, button), daemon=True).start()
    QTimer.singleShot(700, lambda: answer_qt(color, button)); QTimer.singleShot(25000, late)
    page.materials._squares[key].click()                                # returns when the color window has closed
    waiting[0] = False
    pause(.3)
    return page.materials.colors()


window = open_window(1500, 860); settle(window, .1)
window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .1)
page = window.po_solver.workspace
browse(page, work / 'two.exo'); looks(page, '3', '0:90:30', '0'); coat(page, work / 'ram.csv', 1); read(page)
print(f'platform {QApplication.platformName()}', flush=True)
first = page.materials.colors()
colors = click(page, 'nose', (18, 200, 86), 1)
say(colors == {**first, 'nose': '#12c856'}, f'OK with another color: {first} -> {colors}; {said}')
colors = click(page, 'nose', None, 2)
say(colors['nose'] == '#12c856', f'Cancel keeps it: {colors}; {said}')
colors = click(page, 'nose', (1, 2, 3), 2)
say(colors['nose'] == '#12c856', f'another color and Cancel keeps it: {colors}; {said}')
colors = click(page, 'hull', (250, 128, 7), 1)
say(colors == {'hull': '#fa8007', 'nose': '#12c856'}, f'the color of bare metal: {colors}; {said}')
colors = click(page, 'hull', None, 1)
say(colors == {'hull': '#fa8007', 'nose': '#12c856'}, f'OK without a change: {colors}; {said}')
model = page.canvas.model
shown = {name: model.group(name).style['color'] for name in model.group_ids if name.startswith('block/')}
say(shown == {'block/hull': '#fa8007', 'block/nose': '#12c856'}, f'the view shows them: {shown}')
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.stdout.flush(); os._exit(bool(wrong))
