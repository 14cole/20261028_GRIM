"""GRIM started as its launcher does, every tab opened, two files loaded, and the window closed. How does the program end?

    ends_well.py CHECKOUT [RUNS]

GRIM's own main() runs until the last line, without os._exit, which my other scripts use to stop at once. A code other than 0 means that something breaks while
Python, Qt and the libraries are taken down. Four runs go side by side, half of them with files.
"""
import collections
import concurrent.futures
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

INSIDE = r'''
import faulthandler, os, sys
faulthandler.enable()
tree, file = sys.argv[1], sys.argv[2]
sys.path.insert(0, tree)
os.chdir(tree)
from PySide6 import QtCore, QtWidgets
real = QtWidgets.QApplication.exec

def loop(*_):
    app, later = QtWidgets.QApplication.instance(), QtCore.QTimer.singleShot
    w = next(x for x in app.topLevelWidgets() if type(x).__name__ == 'GrimCutWindow')

    def step(k):
        if k < w.main_tabs.count():
            w.main_tabs.setCurrentIndex(k)
            later(350, lambda: step(k + 1))
            return
        w.main_tabs.setCurrentIndex(0)
        if file:
            w._handle_files_dropped([file, file])
        later(900, lambda: (print('rows', w.table.rowCount(), 'closed', w.close(), flush=True)))
    later(500, lambda: step(0))
    return real()

QtWidgets.QApplication.exec = staticmethod(loop)
QtWidgets.QMessageBox.warning = staticmethod(lambda *_, **__: QtWidgets.QMessageBox.StandardButton.Discard)      # GRIM offers to save the recorded script
sys.argv = ['run_gui.py']
from GRIM_Backend.ui.app import main
code = main()
print('main() gave', code, flush=True)
raise SystemExit(code)
'''
tree, runs = Path(sys.argv[1]).resolve(), int(sys.argv[2]) if len(sys.argv) > 2 else 24
work = Path(tempfile.mkdtemp())
sys.path[:0] = [str(tree)]
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid

az, f = np.arange(0, 361., 2.), np.linspace(8, 12, 41)
RcsGrid(az, [0.], f, ['VV', 'HH'], rcs=np.exp(1j * np.add.outer(np.radians(az), f))[:, None, :, None] * np.ones((1, 1, 1, 2)), units=dict(azimuth='deg', elevation='deg', frequency='GHz')).save(str(work / 'turn.grim'))


def one(k):
    home = work / str(k)
    home.mkdir()
    env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home), PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1')
    if os.name != 'nt':
        env.setdefault('QT_QPA_PLATFORM', 'offscreen')
    began = time.monotonic()
    try:
        done = subprocess.run([sys.executable, '-W', 'ignore', '-c', INSIDE, str(tree), str(work / 'turn.grim') if k % 2 else ''], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90)
        return k, done.returncode & 0xFFFFFFFF, time.monotonic() - began, done.stdout.decode('utf-8', 'replace')
    except subprocess.TimeoutExpired as late:
        return k, 'hangs', 90., (late.stdout or b'').decode('utf-8', 'replace')


print(subprocess.run([sys.executable, '-c', 'import sys, PySide6; print("Python", sys.version.split()[0], "PySide6", PySide6.__version__)'], capture_output=True, text=True).stdout.strip(), flush=True)
ends = {False: collections.Counter(), True: collections.Counter()}
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    for k, code, seconds, said in pool.map(one, range(runs)):
        ends[bool(k % 2)][code if isinstance(code, str) else f'{code:#x}'] += 1
        lines = [x for x in said.splitlines() if 'propagateSize' not in x]
        if code != 0 or k < 2:
            print(f'run {k}, {"two files" if k % 2 else "no file"}: ended with {code if isinstance(code, str) else hex(code)} after {seconds:.0f} s\n   ' + '\n   '.join(x[:200] for x in lines[-25:]), flush=True)
for files, count in ends.items():
    print('two files:' if files else 'no file:  ', dict(count))
sys.exit(set(ends[False]) | set(ends[True]) != {'0x0'})
