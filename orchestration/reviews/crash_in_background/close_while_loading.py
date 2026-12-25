"""GRIM's own window: datasets load in the background, as after a drop, while the window that asks for the columns of a table opens and closes.

    close_while_loading.py CHECKOUT [RUNS] [SECONDS] [AT_ONCE]

Each run is a process of its own and ends with the first crash. If the checkout has a function that keeps the garbage collector in the thread of the windows
(install_garbage_collection in GRIM_Backend.ui.app), it is called as GRIM's start does. PYTHONMALLOC=debug overwrites freed memory, so that reading it shows.
COLLECT_AFTER=60 in the environment makes Python collect after 60 new objects rather than 700, and visit all that is newer than GRIM's start each time. What
happens once in hundreds of windows otherwise then happens soon. These are Python's own limits, so they hold for whoever collects.
"""
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

INSIDE = os.environ.get('CLOSE_WHILE_LOADING')
tree, seconds = Path(sys.argv[1]).resolve(), float(sys.argv[3]) if len(sys.argv) > 3 else 60.

if not INSIDE:
    runs, at_once = int(sys.argv[2]) if len(sys.argv) > 2 else 6, int(sys.argv[4]) if len(sys.argv) > 4 else 3
    waiting, running, crashed, closed = list(range(runs)), [], 0, 0
    while waiting or running:
        while waiting and len(running) < at_once:
            said = tempfile.TemporaryFile('w+', encoding='utf-8', errors='replace')
            running.append((waiting.pop(0), said, subprocess.Popen([sys.executable, '-W', 'ignore', *sys.argv], stdout=said, stderr=subprocess.STDOUT, env=dict(os.environ, CLOSE_WHILE_LOADING='1', PYTHONIOENCODING='utf-8'))))
        number, said, run = running.pop(0)
        run.wait()
        said.seek(0)
        text = said.read()
        counts = re.findall(r'closed (\d+) windows, loaded (\d+) files, ([\d.]+) s, (\d+) MiB', text)
        last = counts[-1] if counts else ('0', '0', '0', '0')
        closed += int(last[0])
        ended = 'no crash' if run.returncode == 0 else f'CRASHED ({run.returncode & 0xFFFFFFFF:#x})'
        crashed += run.returncode != 0
        print(f'run {number}: {ended}; closed {last[0]} windows beside {last[1]} files in {last[2]} s, {last[3]} MiB', flush=True)
        if run.returncode:
            at = re.search(r'(Fatal Python error|Windows fatal exception)[\s\S]{0,700}', text)
            print('   ' + (at.group(0) if at else text[-700:]).replace('\n', '\n   '), flush=True)
    print(f'{crashed} of {runs} runs crashed, {closed} windows closed')
    sys.exit(bool(crashed))

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('MPLBACKEND', 'Agg')
sys.argv[1:] = [str(tree), tempfile.mkdtemp()]
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / 'checks')]
import numpy as np
from probe_kit import Probe, leave

p = Probe('close', paths=('tools/GHOST',), limit=seconds * 3 + 120)
app = p.app()
from GRIM_Backend.ui import app as module
if hasattr(module, 'install_garbage_collection'):
    module.install_garbage_collection(app)
w = p.window()
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.table_import import create_table_import_dialog

files, rng = [], np.random.default_rng(1)
for k in range(40):
    az = np.arange(0., 90., 5.)
    RcsGrid(az, [0.], [9., 10.], ['VV', 'HH'], rcs=rng.normal(size=(len(az), 1, 2, 2)) + 0j, units=dict(azimuth='deg', elevation='deg', frequency='GHz')).save(str(p.work / f'part {k}.grim'))
    files.append(str(p.work / f'part {k}.grim'))
table = p.work / 'table.csv'
table.write_text('freq,angle one,angle two,level\n' + ''.join(f'{f},{a},0,{f * a}\n' for f in (8, 9, 10) for a in range(5)), encoding='utf-8')


def memory():
    try:
        import psutil
        return psutil.Process().memory_info().rss / 2 ** 20
    except ImportError:
        return 0.


create_table_import_dialog(w, str(table)).deleteLater()      # imports what it needs
app.processEvents()
if os.environ.get('COLLECT_AFTER'):
    import gc
    gc.collect(), gc.freeze(), gc.collect()
    gc.set_threshold(int(os.environ['COLLECT_AFTER']), 1, 1)
began, closed, loaded, told = time.monotonic(), 0, 0, 0.
while time.monotonic() < began + seconds:
    if not w._background_job_active() and not w._pending_import_batches:
        w.table.setRowCount(0)
        w._handle_files_dropped(files)
        loaded += len(files)
    dialog = create_table_import_dialog(w, str(table))
    dialog.show()
    for _ in range(3):
        app.processEvents()
    dialog.close()
    dialog.deleteLater()
    del dialog
    app.processEvents()
    from PySide6.QtCore import QCoreApplication, QEvent
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    closed += 1
    if time.monotonic() - told > .5:
        told = time.monotonic()
        print(f'closed {closed} windows, loaded {loaded} files, {told - began:.1f} s, {memory():.0f} MiB', flush=True)
print(f'closed {closed} windows, loaded {loaded} files, {time.monotonic() - began:.1f} s, {memory():.0f} MiB', flush=True)
os._exit(0)
