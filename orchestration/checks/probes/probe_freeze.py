"""Combine datasets again and again, and see whether the window ever stops answering.

A freeze comes only now and then, so single runs of the other probes miss it. Each kind of work runs in a process of
its own. When one makes no progress for 40 s, the stacks of all its threads are recorded, below Python too.
"""
import os
import pathlib
import subprocess
import sys
import time

SECONDS = float(os.environ.get('PROBE_SECONDS', 40))
# PySide6 6.12.0 with Python 3.11 on Linux loses references to None and ends after a while (probe_environment).
MOST = int(os.environ.get('PROBE_MOST', 10 ** 9 if sys.platform == 'win32' else 30))
KINDS = {
    'sum': 'add two datasets coherently and delete the result',
    'image': 'the same with an ISAR image in between',
    'open': 'open a file, add it and delete both',
}

if len(sys.argv) > 3:                               # one child: CHECKOUT OUTPUT_FOLDER KIND
    kind = sys.argv[3]
    import probe_kit
    import numpy as np
    p = probe_kit.Probe(f'freeze-{kind}', limit=3600)
    window = p.window()
    from PySide6.QtCore import QEventLoop, QItemSelectionModel, QTimer
    from GRIM_Backend.datasets.grid import RcsGrid
    az, el, f = np.arange(-15, 16, 1.5), np.array([30.]), np.linspace(8, 11, 13)
    for name in ('first', 'second', 'third'):
        RcsGrid(az, el, f, ['VV', 'HH', 'VH'], rcs=probe_kit.point_targets(az, el, f, ['VV', 'HH', 'VH'])).save(
            str(p.work / f'{name}.grim'))
    # Asked the other way around, _background_job_active() can meet a thread object that Qt has just deleted.
    table, idle = window.table, lambda: window._background_worker is None and not window._background_job_active()

    def wait(until):
        """Let the window work as in real use, where it reacts to a finished job at once. Polling hides the freeze."""
        loop, look = QEventLoop(), QTimer()
        look.timeout.connect(lambda: until() and loop.quit())
        look.start(20)
        loop.exec()

    def load(*names):
        rows = table.rowCount()
        window._handle_files_dropped([str(p.work / f'{name}.grim') for name in names])
        wait(lambda: table.rowCount() == rows + len(names) and idle())

    def select(*rows):
        table.clearSelection()
        for row in rows:
            table.selectionModel().setCurrentIndex(table.model().index(row, 0), QItemSelectionModel.SelectionFlag.Select
                                                   | QItemSelectionModel.SelectionFlag.Rows)
        p.pump()

    load('first', 'second')
    done, end = 0, time.time() + SECONDS
    while time.time() < end and done < MOST:
        if kind == 'open':
            load('third')
        if kind == 'image':
            select(0)
            window._activate_plot_tab('isar')
            window._plot_controls_by_tab['isar']['isar_image'].click()
            wait(lambda: not getattr(window, '_isar_busy', False))
        rows = table.rowCount()
        select(rows - 2, rows - 1)
        window.btn_coherent_add.click()
        wait(lambda: idle() and table.rowCount() == rows + 1)
        select(*range(2, rows + 1))
        window.btn_dataset_delete.click()
        p.pump()
        done += 1
        print(done, flush=True)
    print(f'finished {done}', flush=True)
    for problem in p.problems[:3]:
        print(problem['where'], problem['error'], problem.get('trace', ''), flush=True)
    probe_kit.leave(1 if p.problems else 0)

import probe_kit
from run import native_stacks

p = probe_kit.Probe('freeze', limit=int(SECONDS) + 700)
hunting = os.environ.get('PROBE_KINDS')             # a long run after a known freeze: names of kinds, repeats allowed
wanted = (hunting or ','.join(KINDS)).split(',')
running = {}
for number, kind in enumerate(wanted):
    log = open(p.work / f'{number}.txt', 'w+b')
    running[number, kind] = subprocess.Popen([sys.executable, __file__, str(p.tree), str(p.out), kind], cwd=p.tree,
                                             stdout=log, stderr=subprocess.STDOUT), log
sizes = {key: (0, time.time()) for key in running}
if hunting:                                         # does the debugger work, and are its symbols at hand?
    time.sleep(15)
    print('a healthy process, to compare:\n' + native_stacks(next(iter(running.values()))[0].pid), flush=True)
while running:
    time.sleep(1)
    for key, (child, log) in list(running.items()):
        size = os.path.getsize(log.name)
        if size != sizes[key][0]:
            sizes[key] = size, time.time()
        frozen = time.time() - sizes[key][1] > 40
        if child.poll() is None and not frozen:
            continue
        stacks = native_stacks(child.pid) if frozen else ''
        if frozen:
            child.kill()
        code = child.wait()
        text = pathlib.Path(log.name).read_text('utf-8', 'replace').strip().splitlines()
        counts = [line for line in text if line.isdigit() or line.startswith('finished')]
        state = 'frozen' if frozen else f'exit code {code}'
        print(f'{key[1]}: {state}, rounds {counts[-1] if counts else 0}\n{stacks}', flush=True)
        p.check(f'{KINDS[key[1]]}, again and again ({key[0]})', code == 0 and not frozen,
                f'{state} after round {counts[-1] if counts else 0}:\n' + '\n'.join(text[-14:]))
        del running[key]
p.finish()
