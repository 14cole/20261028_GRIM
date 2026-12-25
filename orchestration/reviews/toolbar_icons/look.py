"""How well the icons of Matplotlib's tool bars can be seen in each theme: look.py CHECKOUT

Prints the contrast between icon and button (1 is invisible, 3 is the least for icons in the usual accessibility rules)."""
import os
import sys
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'checks'))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ['MPLBACKEND'] = 'Agg'
sys.argv[1:] = [sys.argv[1], tempfile.mkdtemp()]
from probe_kit import Probe                                                          # noqa: E402

p = Probe('toolbar_icons', paths=('tools/GHOST', 'tools/FREDDY'), limit=300)
import numpy as np                                                                   # noqa: E402
from matplotlib.backends.backend_qt import NavigationToolbar2QT                       # noqa: E402

made, make = [], NavigationToolbar2QT.__init__


def noted(self, *args, **options):
    make(self, *args, **options)
    place = [f for f in traceback.extract_stack() if 'matplotlib' not in f.filename and f.filename != __file__][-1]
    made.append((self, f'{os.path.basename(place.filename)}:{place.lineno}'))


NavigationToolbar2QT.__init__ = noted
window, app = p.window(), p.app()
from PySide6 import QtGui, QtWidgets                                                 # noqa: E402


def light(color):
    c = np.asarray(color) / 255.
    c = np.where(c <= .03928, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def contrast(button, back):
    """Between the icon's most solid points and the color that the theme gives to buttons."""
    picture = button.defaultAction().icon().pixmap(24, 24).toImage().convertToFormat(QtGui.QImage.Format.Format_ARGB32)
    pixels = np.frombuffer(picture.constBits(), np.uint8).reshape(-1, 4)
    ink = pixels[pixels[:, 3] > 250][:, 2::-1].mean(0)
    a, b = sorted((light(back.getRgb()[:3]), light(ink)))
    return (b + .05) / (a + .05)


def settle():
    for _ in range(4):
        app.processEvents()


window.resize(1300, 750)
for i in range(window.main_tabs.count()):
    window.main_tabs.setCurrentIndex(i)
    settle()
from GRIM_Backend.ui import engineering_analysis, image_comparison                    # noqa: E402
dialogs = [engineering_analysis.EngineeringAnalysisDialog(window), image_comparison.ImageComparisonDialog(window)]
themes = [a for m in window.menuBar().actions() for s in m.menu().actions() if s.menu() for a in s.menu().actions()]
bad = 0
for theme in themes:
    theme.trigger()
    settle()
    back = QtGui.QColor(str(window.application_palette['panel_bg']))
    for bar, place in made:
        found = [contrast(b, back) for b in bar.findChildren(QtWidgets.QToolButton)
                 if b.isEnabled() and b.defaultAction() is not None and not b.defaultAction().icon().isNull()]
        if found:
            bad += min(found) < 3
            print(f'{"right" if min(found) >= 3 else "WRONG"} {theme.text():16s} {place:30s} contrast {min(found):5.1f}', flush=True)
print('ALL RIGHT' if not bad else f'{bad} WRONG', flush=True)
sys.stdout.flush()
os._exit(bool(bad))
