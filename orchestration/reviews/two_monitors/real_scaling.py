"""The scaling of the display changes while GRIM is open, as in the settings of Windows, with every tab opened before.

    real_scaling.py CHECKOUT

On Windows this changes the resolution and the scaling of the real display, so it is only for a machine that nobody works on. It puts both back at the end. On other
systems it takes monitors that Qt simulates. After each change every tab must be as sharp as in a GRIM that was started with this scaling: each plot has as many
pixels as its place on the screen, and the pictures of the tabs are the same. Pictures that differ are printed as base64, half as large.

The changes arrive while GRIM's event loop runs, as in real use, or while a dialog is open ("d" after the scaling). That matters: PySide6 only reports an error in a
Python function that the event loop calls. When Python code made Qt call it, the error goes back to that code, and with Python 3.11 this can end the program.
"""
import base64
import ctypes
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SCALES, REAL = (100, 125, 150, 175, 200, 225, 250, 300, 350, 400, 450, 500), os.name == 'nt'


# --- the display of Windows -----------------------------------------------------------------------------------------
def display():
    """The scaling now and the largest one possible, and a function that sets it. Windows' settings use these two calls, which are not documented."""
    from ctypes import wintypes as t
    user = ctypes.WinDLL('user32')

    class Header(ctypes.Structure):
        _fields_ = [('type', ctypes.c_int), ('size', t.UINT), ('low', t.DWORD), ('high', t.LONG), ('id', t.UINT)]

    class Get(ctypes.Structure):
        _fields_ = [('header', Header), ('least', ctypes.c_int), ('now', ctypes.c_int), ('most', ctypes.c_int)]

    class Set(ctypes.Structure):
        _fields_ = [('header', Header), ('wanted', ctypes.c_int)]

    paths, modes = t.UINT(), t.UINT()
    said = user.GetDisplayConfigBufferSizes(2, ctypes.byref(paths), ctypes.byref(modes))
    assert said == 0 and paths.value, f'GetDisplayConfigBufferSizes says {said}, {paths.value} displays'
    path, mode = (t.UINT * (18 * paths.value))(), (t.UINT * (16 * modes.value))()
    said = user.QueryDisplayConfig(2, ctypes.byref(paths), path, ctypes.byref(modes), mode, None)
    assert said == 0, f'QueryDisplayConfig says {said}'
    low, high, number = path[0], ctypes.c_int(path[1]).value, path[2]
    get = Get(Header(-3, ctypes.sizeof(Get), low, high, number))
    said = user.DisplayConfigGetDeviceInfo(ctypes.byref(get))
    assert said == 0, f'DisplayConfigGetDeviceInfo says {said}'

    def change(percent):
        return user.DisplayConfigSetDeviceInfo(ctypes.byref(Set(Header(-4, ctypes.sizeof(Set), low, high, number), SCALES.index(percent) + get.least)))
    return SCALES[get.now - get.least], SCALES[get.most - get.least], change


def largest_resolution():
    """More room allows more scaling. The resolution goes back by itself when this process ends."""
    from ctypes import wintypes as t

    class Mode(ctypes.Structure):
        _fields_ = [('name', t.WCHAR * 32), ('versions', t.WORD * 2), ('size', t.WORD), ('extra', t.WORD), ('fields', t.DWORD), ('place', t.LONG * 2), ('turn', t.DWORD * 2), ('printer', ctypes.c_short * 5),
                    ('form', t.WCHAR * 32), ('pixels', t.WORD), ('bits', t.DWORD), ('width', t.DWORD), ('height', t.DWORD), ('flags', t.DWORD), ('rate', t.DWORD), ('rest', t.DWORD * 8)]
    user, found, k = ctypes.WinDLL('user32'), [], 0
    while user.EnumDisplaySettingsW(None, k, ctypes.byref(mode := Mode(size=ctypes.sizeof(Mode)))):
        found.append((mode.width * mode.height, mode.width, mode.height))
        k += 1
    best = max(x for x in found if x[1] <= 3840)
    mode = Mode(size=ctypes.sizeof(Mode), fields=0x80000 | 0x100000, width=best[1], height=best[2])
    return f'{best[1]} x {best[2]} of {len(found)} kinds, said {user.ChangeDisplaySettingsW(ctypes.byref(mode), 4)}'


if sys.argv[1] == '--scale':
    print(display()[2](int(sys.argv[2])))
    sys.exit()

# --- the runs --------------------------------------------------------------------------------------------------------
if not os.environ.get('SCALING'):
    print(subprocess.run([sys.executable, '-c', 'import sys, PySide6; print("Python", sys.version.split()[0], "PySide6", PySide6.__version__)'], capture_output=True, text=True).stdout.strip(), flush=True)
    before, there = 100, (150, 200)
    wide = 9999
    if REAL:
        print('resolution:', best := largest_resolution(), flush=True)
        wide = int(best.split()[0])
        time.sleep(3)
        before, most, change = display()
        print(f'scaling now {before} percent, at most {most} percent', flush=True)
        there = tuple(x for x in (125, 150, 175, 200) if x <= most and 12.7 * x <= wide)[-2:]
    wrong, pictures = 0, Path(tempfile.mkdtemp())
    try:
        for title, plan in (*((f'started at {x} percent', [x]) for x in there), ('changed while open', [100, *there, 100, f'{there[0]}d', '100d', f'{there[1]}d'])):
            if REAL:
                print(f'set to {plan[0]} percent:', display()[2](plan[0]), flush=True)
                time.sleep(3)
            done = subprocess.run([sys.executable, '-W', 'ignore', __file__, sys.argv[1], str(pictures), *map(str, plan)], env=dict(os.environ, SCALING='1', PYTHONIOENCODING='utf-8'), stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
            lines = [line for line in done.stdout.splitlines() if 'propagateSize' not in line and 'Extension modules' not in line]
            # The answer is the last line, not the code: os._exit at the end of this script sometimes gives an access violation on Windows (see ends_well.py of crash_in_background).
            right = any(line.startswith('all done; 0 Python errors') for line in lines) and 'WRONG' not in done.stdout
            wrong += not right
            print(f'{"right" if right else "WRONG"} {title}: ended with {done.returncode & 0xFFFFFFFF:#x}\n   ' + '\n   '.join(line if line.startswith('PICTURE') else line[:230] for line in lines[-60:]), flush=True)
    finally:
        if REAL:
            print(f'back to {before} percent:', display()[2](before), flush=True)
    print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
    sys.exit(bool(wrong))

os.environ.setdefault('MPLBACKEND', 'Agg')
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / 'checks')]
pictures, plan = Path(sys.argv[2]), [(int(x.rstrip('d')), x.endswith('d')) for x in sys.argv[3:]]
sys.argv[1:] = [sys.argv[1], tempfile.mkdtemp()]
from probe_kit import Probe

p = Probe('scaling', paths=('tools/GHOST', 'tools/FREDDY'), limit=400)
if REAL:
    os.environ['QT_QPA_PLATFORM'] = 'windows'
else:
    screens = [dict(name=str(x), x=2400 * k, y=0, width=2400, height=1500, logicalDpi=.96 * x, logicalBaseDpi=96, dpr=1) for k, x in enumerate(dict.fromkeys(x for x, _ in plan))]
    (p.work / 'screens.json').write_text(json.dumps(dict(synchronousWindowSystemEvents=False, screens=screens)))
    os.environ['QT_QPA_PLATFORM'] = 'offscreen:configfile=screens.json'
app = p.app()
from PySide6 import QtCore, QtGui, QtWidgets

said, wrong = [], 0
sys.excepthook = lambda kind, error, trace: said.append(f'{kind.__name__}: {error}')
w = p.window()
ROOM = QtCore.QSize(1264, 680)             # every tab fits, also on a display of 1920 x 1080 at 150 percent


def settle(seconds=.6):
    QtCore.QTimer.singleShot(int(1000 * seconds), app.exit)         # quit() would close the window
    app.exec()


def change(percent, dialog):
    global wrong
    if REAL:
        helper, end = subprocess.Popen([sys.executable, __file__, '--scale', str(percent)], stdout=subprocess.PIPE, text=True), time.monotonic() + 30
        shown, poll = QtWidgets.QDialog(w), QtCore.QTimer()
        poll.timeout.connect(lambda: (shown.accept() if dialog else app.exit()) if time.monotonic() > end or helper.poll() is not None and abs(w.devicePixelRatioF() - percent / 100) < .01 else None)
        poll.start(50)
        shown.exec() if dialog else app.exec()
        poll.stop()
        answer = helper.communicate()[0].strip()
    else:
        there = next(s for s in app.screens() if s.name() == str(percent))
        w.windowHandle().setScreen(there)
        w.move(there.geometry().topLeft() + QtCore.QPoint(30, 30))
        answer = 'simulated'
    settle(1.)
    reached = abs(w.devicePixelRatioF() - percent / 100) < .01
    wrong += not reached
    print(f'{"right" if reached else "WRONG"}: display set to {percent} percent{" with a dialog open" if dialog else ""} ({answer}), the window has {w.devicePixelRatioF():g}, the size {w.width()} x {w.height()}, Python errors so far {len(said)}', flush=True)


def look(first):
    """Every tab: its plots, and its picture against the one of a GRIM that was started like this."""
    global wrong
    ratio = w.devicePixelRatioF()
    w.resize(ROOM)
    settle(.2)
    if w.size() != ROOM:                    # in the first call after a change, Qt takes the window's frame to be as wide as before
        w.resize(ROOM)
        settle(.2)
    if w.size() != ROOM:
        print(f'   the window has {w.width()} x {w.height()}, not {ROOM.width()} x {ROOM.height()}', flush=True)
    for i in range(w.main_tabs.count()):
        name = w.main_tabs.tabText(i)
        w.main_tabs.setCurrentIndex(i)
        settle()
        plots = [c for c in w.findChildren(QtWidgets.QWidget) if hasattr(c, 'mpl_connect') and c.isVisible()]
        bad = []
        for c in plots:
            size = c.get_width_height(physical=True)
            if abs(c.device_pixel_ratio - ratio) > .01 or max(abs(size[0] - c.width() * ratio), abs(size[1] - c.height() * ratio)) > 2.5:
                bad.append(f'{size[0]} x {size[1]} pixels for {c.width()} x {c.height()} at {c.device_pixel_ratio:g}')
        if app.focusWidget():
            app.focusWidget().clearFocus()                      # no blinking cursor
        app.processEvents()
        image = w.grab().toImage().convertToFormat(QtGui.QImage.Format.Format_RGB32)
        kept, told = pictures / f'{round(ratio * 100)} {name}.png', ''
        if first:
            image.save(str(kept))
        elif kept.exists():
            other = QtGui.QImage(str(kept)).convertToFormat(QtGui.QImage.Format.Format_RGB32)
            if other.size() != image.size():
                told = f', picture of {image.width()} x {image.height()}, not {other.width()} x {other.height()}'
            else:
                import numpy as np
                a, b = (np.frombuffer(x.constBits(), np.uint8).reshape(x.height(), -1, 4)[..., :3].astype(int) for x in (image, other))
                share = (np.abs(a - b).max(axis=2) > 24).mean()
                told = f', {100 * share:.2f} percent of the picture differ'
                if share > .003:
                    ys, xs = np.nonzero(np.abs(a - b).max(axis=2) > 24)
                    told += f' (x {xs.min()} to {xs.max()}, y {ys.min()} to {ys.max()} of {image.width()} x {image.height()})'
                    for which, picture in (('now', image), ('started', other)):
                        store = QtCore.QBuffer()
                        store.open(QtCore.QIODevice.OpenModeFlag.WriteOnly)
                        picture.scaledToWidth(picture.width() // 2, QtCore.Qt.TransformationMode.SmoothTransformation).save(store, 'PNG')
                        print(f'PICTURE {name} {which} ' + base64.b64encode(bytes(store.data())).decode(), flush=True)
        if not w.isVisible():
            bad.append('the window is closed')
        wrong += bool(bad)
        print(f'   {"WRONG" if bad else "right"} {name} at {ratio:g}: {len(plots)} plots{told}' + ''.join(f'\n      {x}' for x in bad), flush=True)


settle(1.)
for tab in range(w.main_tabs.count()):     # the window takes the room that the tabs need, each when it is opened first
    w.main_tabs.setCurrentIndex(tab)
    settle(.3)
look(first=len(plan) == 1)
for percent, dialog in plan[1:]:
    change(percent, dialog)
    look(first=False)
print('all done;', len(said), 'Python errors', *sorted(set(said))[:3], flush=True)
sys.stdout.flush()
os._exit(bool(said or wrong))
