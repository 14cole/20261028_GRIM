"""Does the line in the style sheet change anything else? same_look.py CHECKOUT OTHER_CHECKOUT [SCALE]

Takes pictures of all tabs and their pages in all four themes with both versions, and compares them point by point."""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
if '--pictures' not in sys.argv:
    import numpy as np
    scale = sys.argv[3] if len(sys.argv) > 3 else '1'
    folders = [tempfile.mkdtemp() for _ in range(2)]
    running = [subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), tree, folder, scale, '--pictures']) for tree, folder in zip(sys.argv[1:3], folders)]
    assert not any([one.wait() for one in running])
    names, bad = sorted(os.listdir(folders[0])), 0
    assert names == sorted(os.listdir(folders[1])) and len(names) > 20, names
    for name in names:
        a, b = (np.load(os.path.join(folder, name)).astype(int) for folder in folders)
        if a.shape != b.shape:
            print(f'{name[:-4]}: {a.shape} and {b.shape}'); bad += 1; continue
        other = np.abs(a - b).max(axis=2) > 0
        if other.any():
            rows, columns = np.nonzero(other)
            bad += 1
            print(f'{name[:-4]}: {other.sum()} points differ, in columns {columns.min()} to {columns.max()} and rows {rows.min()} to {rows.max()}; before {a[other].mean(axis=0).round()}, now {b[other].mean(axis=0).round()}')
    print(f'scaling {float(scale):.0%}: {len(names)} pictures, {len(names) - bad} the same point by point')
    sys.exit()
tree, folder, scale = sys.argv[1:4]
sys.path.insert(0, os.path.join(HERE, '..', '..', 'checks'))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.update(MPLBACKEND='Agg', QT_SCALE_FACTOR=scale)
sys.argv[1:] = [tree, tempfile.mkdtemp()]
from probe_kit import Probe                                                          # noqa: E402

p = Probe('same_look', paths=('tools/GHOST', 'tools/FREDDY'), limit=300)
import numpy as np                                                                   # noqa: E402
window, app = p.window(), p.app()
from PySide6 import QtGui, QtWidgets                                                 # noqa: E402


def settle():
    for _ in range(6):
        app.processEvents()


window.resize(1301, 751)
themes = [a for m in window.menuBar().actions() for s in m.menu().actions() if s.menu() for a in s.menu().actions()]
for theme in themes:
    theme.trigger()
    settle()
    for i in range(window.main_tabs.count()):
        window.main_tabs.setCurrentIndex(i)
        settle()
        pages = [t for t in window.main_tabs.currentWidget().findChildren(QtWidgets.QTabWidget) if t.isVisible()]
        for number, (page, k) in enumerate([(None, 0)] + [(page, k) for page in pages[:1] for k in range(page.count())]):
            if page is not None:
                page.setCurrentIndex(k)
                settle()
            picture = window.grab().toImage().convertToFormat(QtGui.QImage.Format.Format_RGB888)
            points = np.frombuffer(picture.constBits(), np.uint8).reshape(picture.height(), -1)[:, :3 * picture.width()].reshape(picture.height(), picture.width(), 3)
            np.save(os.path.join(folder, f'{theme.text()} {window.main_tabs.tabText(i)} {number}'.replace('/', '-') + '.npy'), points)
os._exit(0)
