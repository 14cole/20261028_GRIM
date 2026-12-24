"""Open, delete and restore a dataset hundreds of times, each kind of cycle in a process of its own.

A library crash shows no message and comes only now and then, so single runs of the other probes miss it.
"""
import os
import pathlib
import subprocess
import sys
import time

SECONDS = float(os.environ.get('PROBE_SECONDS', 40))
# PySide6 6.12.0 with Python 3.11 on Linux loses references to None and ends after a while (probe_environment).
MOST = int(os.environ.get('PROBE_MOST', 10 ** 9 if sys.platform == 'win32' else 15))
CYCLES = {
    'delete': 'open a file and delete it',
    'undo': 'open a file, delete it, undo, and delete it again',
    'report': 'the same with a PPT preview of the dataset',
    'export': 'the same with a PNG export of that preview',
}

if len(sys.argv) > 3:                               # one child: CHECKOUT OUTPUT_FOLDER KIND
    kind = sys.argv[3]
    import probe_kit
    import numpy as np
    p = probe_kit.Probe(f'imports-{kind}')
    window = p.window()
    from GRIM_Backend.datasets.grid import RcsGrid
    az, el, f = np.arange(0, 91, 5.), np.array([0., 5.]), np.array([9., 10.])
    for name in ('first', 'second'):
        grid = RcsGrid(az, el, f, ['HH'], rcs=probe_kit.point_targets(az, el, f, ['HH']))
        grid.save(str(p.work / f'{name}.grim'))
    table, ppt = window.table, window.ppt_workspace

    def load(name):
        rows = table.rowCount()
        window._handle_files_dropped([str(p.work / f'{name}.grim')])
        p.pump(lambda: table.rowCount() == rows + 1 and not window._background_job_active(), what='the file to open')

    def delete():
        row = [table.item(r, 0).text() for r in range(table.rowCount())].index('second')
        table.clearSelection()
        table.selectRow(row)
        window.btn_dataset_delete.click()
        p.pump()

    load('first')
    if kind in ('report', 'export'):
        tabs = window.main_tabs
        tabs.setCurrentIndex([tabs.tabText(i) for i in range(tabs.count())].index('PPT'))
        p.pump()
    pictures = p.work / 'pictures'
    pictures.mkdir()
    done, end = 0, time.time() + SECONDS
    while time.time() < end and done < MOST:
        load('second')
        if kind in ('report', 'export'):
            ppt.build_preview_button.click()
            p.pump()
        if kind == 'export':
            if not ppt.export_images_button.isEnabled():
                raise SystemExit(f'no preview: {ppt.status_label.text()}')
            p.files.append(pictures)
            ppt.export_images_button.click()
            p.pump(lambda: not ppt.job_is_running(), what='the export')
        delete()
        if kind != 'delete':
            window.action_dataset_undo_delete.trigger()
            p.pump()
            delete()
        done += 1
        if done % 10 == 0:
            print(done, flush=True)
    print(f'finished {done}', flush=True)
    if p.problems:
        print(p.problems[:3])
    probe_kit.leave(1 if p.problems else 0)

import probe_kit

p = probe_kit.Probe('imports', limit=int(SECONDS) + 200)
wanted = os.environ.get('PROBE_CYCLES', ','.join(CYCLES)).split(',')
running = {kind: subprocess.Popen([sys.executable, __file__, str(p.tree), str(p.out), kind], cwd=p.tree, text=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for kind in wanted}
for kind, child in running.items():
    text = child.communicate(timeout=SECONDS + 180)[0].strip().splitlines()
    counts = [line for line in text if line.isdigit() or line.startswith('finished')]
    print(f"{kind}: exit code {child.returncode}, cycles {counts[-1] if counts else 0}", flush=True)
    p.check(f'{CYCLES[kind]}, again and again', child.returncode == 0,
            f'exit code {child.returncode} after cycle {counts[-1] if counts else 0}:\n' + '\n'.join(text[-14:]))
p.finish()
