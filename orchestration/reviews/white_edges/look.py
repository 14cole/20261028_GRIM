"""White lines at the edges of plots when Windows scales by 125, 150 or 175 percent: look.py CHECKOUT [SCALE [tried]]

Goes through all tabs, all pages in them and four window sizes in the theme "Dark", and looks at the outermost points of every plot as it is on the screen.
Matplotlib first fills a plot with white and then puts the picture on it. Where the size in points times the scaling is not a whole number, a line stays
white. With `tried`, GRIM's style sheet gives all of Matplotlib's plots the background that the plots of the Plotting tab have already.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 3:                                        # all scalings, one after the other
    bad = 0
    for scale in ('1.25', '1.5', '1.75'):
        bad += subprocess.call([sys.executable, '-W', 'ignore', os.path.abspath(__file__), sys.argv[1], scale])
    print('ALL RIGHT' if not bad else 'WRONG', flush=True)
    sys.exit(bool(bad))
tree, scale, tried = sys.argv[1], sys.argv[2], 'tried' in sys.argv
sys.path.insert(0, os.path.join(HERE, '..', '..', 'checks'))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.update(MPLBACKEND='Agg', QT_SCALE_FACTOR=scale)
sys.argv[1:] = [tree, tempfile.mkdtemp()]
from probe_kit import Probe                                                          # noqa: E402

p = Probe('white_edges', paths=('tools/GHOST', 'tools/FREDDY'), limit=300)
import numpy as np                                                                   # noqa: E402
from matplotlib.backends.backend_qt import FigureCanvasQT                            # noqa: E402
from matplotlib.colors import to_rgb                                                 # noqa: E402
if tried:
    from GRIM_Backend.ui import theme as style
    own = style.build_qss
    style.build_qss = lambda palette, *more, **options: own(palette, *more, **options) + '\nFigureCanvasQT { background: transparent; }\n'
window, app = p.window(), p.app()
from PySide6 import QtGui, QtWidgets                                                 # noqa: E402
if tried:                                                    # wherever GRIM had taken the function from
    for module in list(sys.modules.values()):
        if getattr(module, '__name__', '').startswith('GRIM_Backend') and getattr(module, 'build_qss', None) is own:
            module.build_qss = style.build_qss


def settle():
    for _ in range(5):
        app.processEvents()


def points(widget):
    picture = widget.grab().toImage().convertToFormat(QtGui.QImage.Format.Format_RGB888)
    return np.frombuffer(picture.constBits(), np.uint8).reshape(picture.height(), -1)[:, :3 * picture.width()].reshape(picture.height(), picture.width(), 3).copy()     # Qt frees the picture


def edges():
    """The plots that can be seen now with a white line, and at which sides."""
    for canvas in window.findChildren(FigureCanvasQT):
        if not canvas.isVisible() or canvas.width() < 30 or canvas.visibleRegion().isEmpty():
            continue
        name = f'{type(canvas).__module__.split(".")[-1]}.{type(canvas).__name__} in {type(canvas.parent()).__name__}'
        seen.add(name)
        where.setdefault(name, set()).add(window.main_tabs.tabText(window.main_tabs.currentIndex()))
        if min(to_rgb(canvas.figure.get_facecolor())) > .9:
            continue                                         # white anyway, as a slide
        picture = points(canvas)
        sides = [side for side, line in dict(right=picture[:, -1], bottom=picture[-1], left=picture[:, 0], top=picture[0]).items()
                 if (line.min(axis=1) > 200).mean() > .9]
        if sides:
            found.setdefault(name, []).append((window.main_tabs.tabText(window.main_tabs.currentIndex()), window.width(), window.height(), '+'.join(sides)))


themes = [a for m in window.menuBar().actions() for s in m.menu().actions() if s.menu() for a in s.menu().actions()]
next(a for a in themes if a.text() == 'Dark').trigger()
settle()
seen, found, where = set(), {}, {}
for size in ((1300, 750), (1301, 751), (1302, 753), (1303, 755)):
    window.resize(*size)
    for i in range(window.main_tabs.count()):
        window.main_tabs.setCurrentIndex(i)
        settle()
        pages = [t for t in window.main_tabs.currentWidget().findChildren(QtWidgets.QTabWidget) if t.isVisible()]
        edges()
        for page in pages:
            for k in range(page.count()):
                page.setCurrentIndex(k)
                settle()
                edges()
if hasattr(window, '_show_plot_workspace'):
    for page in window._plot_contexts:
        window._show_plot_workspace(page)
        settle()
        edges()
print(f'scaling {float(scale):.0%}{", tried" if tried else ""}: {len(seen)} kinds of plots seen, {len(found)} with a white line')
for name, places in sorted(found.items()):
    print(f'   WRONG {name}: {len(places)} times in {", ".join(sorted({p[0] for p in places}))}, as at {places[0][1]} x {places[0][2]}, {places[0][3]}')
for name in sorted(seen - set(found)):
    print(f'   right {name}, seen in {", ".join(sorted(where[name]))}')
sys.stdout.flush()
os._exit(bool(found))
