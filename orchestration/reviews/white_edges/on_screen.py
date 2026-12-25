"""The edges of all plots as they are on the screen, not as `grab()` paints them: on_screen.py CHECKOUT SCALE [THEME,THEME]

`grab()` paints the window's background under every plot first. On the screen Qt leaves that out, because Matplotlib says that it fills the whole plot. So a line
that Matplotlib does not fill can show what was there before. This script reads the screen (or what the "offscreen" platform would put there), goes through all
tabs and pages at several window sizes, and reports the outermost lines of a plot that are neither the plot's own color, nor the window's color around it, nor a mixture of these.
"""
import ctypes
import os
import sys
import tempfile
import time
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
tree, scale, wanted = sys.argv[1], sys.argv[2], sys.argv[3].split(',') if len(sys.argv) > 3 else ['Dark', 'Windows Classic']
sys.path.insert(0, os.path.join(HERE, '..', '..', 'checks'))
os.environ.setdefault('QT_QPA_PLATFORM', 'windows' if os.name == 'nt' else 'offscreen')
os.environ.update(MPLBACKEND='Agg', QT_SCALE_FACTOR=scale)
sys.argv[1:] = [tree, tempfile.mkdtemp()]
from probe_kit import Probe                                                          # noqa: E402

p = Probe('on_screen', paths=('tools/GHOST', 'tools/FREDDY'), limit=600)
import numpy as np                                                                   # noqa: E402
from matplotlib.backends.backend_qt import FigureCanvasQT                            # noqa: E402
from matplotlib.colors import to_rgb                                                 # noqa: E402
window, app = p.window(), p.app()
from PySide6 import QtCore, QtGui, QtWidgets                                         # noqa: E402

from GRIM_Backend.ui.palette import APPLICATION_PALETTES                             # noqa: E402

REAL = app.platformName() == 'windows'
window_colors = {name: [255 * np.array(to_rgb(colors[key])) for key in ('panel_bg', 'win_bg') if str(colors.get(key, '')).startswith('#')] for name, colors in APPLICATION_PALETTES.items()}
seen, found, colors = set(), {}, {}


def settle(rounds=6):
    for _ in range(rounds):
        app.processEvents()
        if REAL:
            time.sleep(.02)


def picture():
    """The window as it is on the screen, in the screen's own points."""
    if REAL:
        user, handle, corner, room = ctypes.windll.user32, ctypes.c_void_p(int(window.winId())), wintypes.POINT(0, 0), wintypes.RECT()
        assert user.ClientToScreen(handle, ctypes.byref(corner)) and user.GetClientRect(handle, ctypes.byref(room))
        image = window.screen().grabWindow(0).toImage().copy(corner.x, corner.y, room.right, room.bottom)      # Qt's own numbers are rounded
    else:
        image = window.backingStore().paintDevice().copy()           # what the platform would put on a screen
    image = image.convertToFormat(QtGui.QImage.Format.Format_RGB888)
    return np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), -1)[:, :3 * image.width()].reshape(image.height(), image.width(), 3).astype(int)


def edges(theme):
    shot, ratio = picture(), window.devicePixelRatio()
    for canvas in window.findChildren(FigureCanvasQT):
        if not canvas.isVisible() or canvas.width() < 30 or canvas.visibleRegion().isEmpty() or canvas.visibleRegion().boundingRect() != canvas.rect():
            continue
        corner = canvas.mapTo(window, QtCore.QPoint(0, 0))
        left, top = round(corner.x() * ratio), round(corner.y() * ratio)
        right, bottom = round((corner.x() + canvas.width()) * ratio), round((corner.y() + canvas.height()) * ratio)
        if right > shot.shape[1] or bottom > shot.shape[0]:
            continue
        name = f'{type(canvas).__module__.split(".")[-1]}.{type(canvas).__name__} in {type(canvas.parent()).__name__}'
        seen.add(name)
        own = np.rint(255 * np.array(to_rgb(canvas.figure.get_facecolor())))
        for side, line, beside in (('right', shot[top:bottom, right - 1], shot[top:bottom, right:right + 1]), ('bottom', shot[bottom - 1, left:right], shot[bottom:bottom + 1, left:right]),
                                   ('left', shot[top:bottom, left], shot[top:bottom, max(left - 1, 0):left]), ('top', shot[top, left:right], shot[max(top - 1, 0):top, left:right])):
            middle = line[len(line) // 10: -len(line) // 10]
            around = np.median(beside.reshape(-1, 3), axis=0) if beside.size else own
            known = np.stack([own, around, *window_colors[theme]])      # a border that covers a part of a point mixes these colors
            other = ((middle > known.max(axis=0) + 6) | (middle < known.min(axis=0) - 6)).any(axis=1)
            if other.mean() > .3:
                shade = tuple(int(v) for v in np.median(middle[other], axis=0))
                found.setdefault((theme, name, side), []).append((window.main_tabs.tabText(window.main_tabs.currentIndex()), f'{window.width()} x {window.height()}', shade, tuple(int(v) for v in own), tuple(int(v) for v in around)))


themes = [a for m in window.menuBar().actions() for s in m.menu().actions() if s.menu() for a in s.menu().actions()]
if REAL:                                                     # nothing else may cover it
    window.setWindowFlag(QtCore.Qt.WindowType.WindowStaysOnTopHint)
    window.show()
    window.move(0, 0)
    print('screen:', window.screen().size().toTuple(), 'at', window.devicePixelRatio())
for theme in wanted:
    next(a for a in themes if a.text() == theme).trigger()
    settle()
    for size in ((1300, 750), (1301, 751), (1302, 753), (1361, 765), (1300, 750)):
        window.resize(*size)
        settle()
        for i in range(window.main_tabs.count()):
            window.main_tabs.setCurrentIndex(i)
            settle()
            edges(theme)
            pages = [t for t in window.main_tabs.currentWidget().findChildren(QtWidgets.QTabWidget) if t.isVisible()]
            for page in pages:
                for k in range(page.count()):
                    page.setCurrentIndex(k)
                    settle()
                    edges(theme)
        # the window grows while a plot is open, as when it is dragged by its corner
        for i in range(window.main_tabs.count()):
            window.main_tabs.setCurrentIndex(i)
            settle()
            for more in (1, 2, 3):
                window.resize(window.width() + 1, window.height() + 1)
                settle()
                edges(theme)
            window.resize(*size)
            settle()
print(f'scaling {float(scale):.0%}, {"the screen" if REAL else "offscreen"}: {len(seen)} kinds of plots seen, {len({k[1] for k in found})} with a line of another color')
for (theme, name, side), places in sorted(found.items()):
    kinds = sorted({p[2] for p in places})
    print(f'   {theme}: {name}, {side}: {len(places)} times in {", ".join(sorted({p[0] for p in places}))}, colors {kinds[:4]}, plot {places[0][3]}, around {places[0][4]}, as at {places[0][1]}')
print('ALL RIGHT' if seen and not found else 'WRONG')
sys.stdout.flush()
os._exit(not seen or bool(found))
