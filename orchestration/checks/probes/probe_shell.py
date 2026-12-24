"""Main window: every tab opens, a dataset loads, and the application closes without an error."""
from probe_kit import Probe, point_targets
import subprocess
import sys

import numpy as np

# The application started the way the launcher does it. Once it runs, every tab is opened and the window closed.
AS_A_USER = '''
import runpy, sys
from PySide6 import QtCore, QtWidgets
run = QtWidgets.QApplication.exec
def visit():
    window = next(w for w in QtWidgets.QApplication.topLevelWidgets() if type(w).__name__ == 'GrimCutWindow')
    for i in range(window.main_tabs.count()):
        window.main_tabs.setCurrentIndex(i)
        QtWidgets.QApplication.processEvents()
    QtCore.QTimer.singleShot(500, window.close)
def started(*_):
    QtCore.QTimer.singleShot(0, visit)
    return run()
QtWidgets.QApplication.exec = started
sys.argv = [sys.argv[1]]
runpy.run_path(sys.argv[0], run_name='__main__')
'''

p = Probe('shell')
with p.step('start'):
    window = p.window()
    tabs = window.main_tabs
    p.text('tab order', ' | '.join(tabs.tabText(i) for i in range(tabs.count())))
for index in range(tabs.count()):
    label = tabs.tabText(index)
    with p.step(f'open {label}'):
        tabs.setCurrentIndex(index)
        p.pump()
        shown = tabs.widget(index)
        p.text(f'{label} opens', type(shown).__name__)
        p.check(f'{label} is visible', shown.isVisible() and tabs.currentIndex() == index)
        grab = window.grab().toImage()
        p.check(f'{label} draws', grab.width() >= 1000 and grab.height() >= 700, f'{grab.width()}x{grab.height()}')
with p.step('status'):
    p.text('status after opening every tab', window.status.currentMessage())
with p.step('load a dataset'):
    from GRIM_Backend.datasets.grid import RcsGrid
    az, el, f = np.arange(-30, 30.5, .5), np.array([0., 5.]), np.linspace(8, 12, 41)
    grid = RcsGrid(az, el, f, ['VV', 'HH'], rcs=point_targets(az, el, f),
                   units={'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz'})
    path = p.work / 'targets.grim'
    grid.save(str(path))
    before = window.table.rowCount()
    window._handle_files_dropped([str(path)])
    p.pump(lambda: window.table.rowCount() > before, what='the dataset to appear in the table')
    p.value('rows added', window.table.rowCount() - before)
    # The window may refuse to close until it has cleared the finished load away.
    p.pump(lambda: window._background_worker is None, what='the load to end')
with p.step('close'):
    window.close()
    p.pump()
    p.check('window closed', not window.isVisible())
with p.step('start and close as a user does'):
    done = subprocess.run([sys.executable, '-c', AS_A_USER, str(p.tree / 'GRIM_Backend' / 'run_gui.py')],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    said = done.stdout.decode('utf-8', 'replace')[-1500:]
    p.check('the application closes without an error', done.returncode == 0,
            f'exit code {done.returncode & 0xffffffff:#x}: {said}' if done.returncode else '')
p.finish()
