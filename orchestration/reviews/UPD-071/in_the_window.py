"""UPD-071: a large body solved with the fast multipole method (FMM) in GRIM's own window, as a user does it.

    in_the_window.py CHECKOUT [solve,cancel,close] [BODY [SCALE]]

Opens the whole application, enters a drawing of ../FMM_direct/speed.py on the GHOST tab's Solver page and leaves everything else as it opens: the
automatic choice of the method, and the mesh check. The body needs more than 6,000 unknowns, where Automatic takes the FMM.
solve   the window's longest standstill, how long the status line can stay the same, what the page and the report say, the exported file against the result
cancel  Cancel at three moments: how long the solve goes on, what stays in memory, and a small body right afterward
close   GRIM closed during the solve: refused with a word, and possible after Cancel
About three minutes with four cores and the default body.
"""
import os
import re
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_LOGGING_RULES', 'default.warning=false')
root, rest = Path(sys.argv[1]).resolve(), sys.argv[2:]
parts = rest[0].split(',') if rest else ['solve', 'cancel', 'close']
body, scale = rest[1] if len(rest) > 1 else 'teeth', float(rest[2]) if len(rest) > 2 else 1.5
here = Path(__file__).resolve().parent
sys.path[:0] = [str(root), str(root / 'tools/GHOST'), str(here), str(here.parent / 'FMM_direct'), str(here.parent / 'UPD-032')]
import gc

import numpy as np
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QMessageBox

app = QApplication.instance() or QApplication([])
import contacts
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.app import GrimCutWindow
from in_the_app import resident
from speed import F, bodies

folder, wrong, told, stood_at = Path(tempfile.mkdtemp()), 0, [], ''
for kind in ('warning', 'question', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, _kind=kind, **k: told.append((_kind, str(a[2]) if len(a) > 2 else '')) or QMessageBox.StandardButton.Yes))


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def pause(seconds, until=None, each=None):
    """The longest time that the window stood still. QTest.qWait would hold up the solving threads."""
    global stood_at
    longest, end = 0., time.perf_counter() + seconds
    while time.perf_counter() < end and not (until and until()):
        began = time.perf_counter()
        app.processEvents()
        if time.perf_counter() - began > longest:
            longest, stood_at = time.perf_counter() - began, page.lbl_status.text()[:60] if 'page' in globals() else ''
        each and each()
        time.sleep(.004)
    return longest


def draw(name, *drawing):
    path = folder / f'{name}.geo'
    path.write_text(contacts.text(*drawing), encoding='utf-8')
    return path


window = GrimCutWindow(settings=QSettings(str(folder / 'grim.ini'), QSettings.IniFormat))
window.resize(1600, 900); window.show(); pause(.5)
tabs = window.main_tabs
tabs.setCurrentIndex([tabs.tabText(i) for i in range(tabs.count())].index('GHOST')); pause(.5)
page = next(w for w in window.findChildren(object) if type(w).__name__ == 'SolverTab')
page.parentWidget().parentWidget().setCurrentWidget(page) if hasattr(page.parentWidget().parentWidget(), 'setCurrentWidget') else None
large, small = draw('large', *bodies(scale)[body]), draw('small', *bodies(.1)['teeth'])


def enter(path, output):
    page.cmb_units.setCurrentText('meters')
    page.cmb_freq_mode.setCurrentIndex(0)
    page.cmb_elev_mode.setCurrentIndex(1)
    if hasattr(page, 'edit_geo_path'):
        page.edit_geo_path.setText(str(path)); page.edit_geo_path.editingFinished.emit()
    else:                                   # since UPD-166 both pages have one geometry
        window.ghost_integration.workspace.geometry_tab.open_file(str(path))
    for field, text in ((page.edit_freq_list, F), (page.edit_elev_start, 0), (page.edit_elev_stop, 360), (page.edit_elev_step, 5), (page.edit_output, folder / output)):
        field.setText(str(text)); field.editingFinished.emit()


def done():
    """The solve has ended, and the page takes the next one."""
    return not page.job_is_running() and page.btn_run.isEnabled()


def solve(path, output, seconds=900, each=None):
    enter(path, output)
    began = time.perf_counter()
    page.btn_run.click()
    still = pause(seconds, done, each)
    return time.perf_counter() - began, still


print(f'      the page opens with: {page.cmb_mesh_workflow.currentText()} | {page.lbl_linear_solver.text() if hasattr(page, "lbl_linear_solver") else ""}', flush=True)
took = 40.
if 'solve' in parts:
    lines = []

    def watch():
        text = page.lbl_status.text()
        stage = re.sub(r' \| .*', '', text)
        if not lines or lines[-1][1] != text:
            lines.append((time.perf_counter(), text, stage))
    took, still = solve(large, 'large', each=watch)
    result = page.last_result or {}
    meta = result.get('metadata', {})
    same = max((b[0] - a[0] for a, b in zip(lines, lines[1:])), default=0.)
    say(meta.get('linear_backend') == 'cpu_fmm' and meta.get('mesh_convergence_certified'), f"solve: {body}, {meta.get('dense_largest_system')} unknowns by {meta.get('linear_backend')}, mesh check passed, {took:.0f} s")
    say(still < .8, f'solve: the window stood still for {still:.2f} s at most, at "{stood_at}"')
    say(same < 3, f'solve: the status line stayed the same for {same:.1f} s at most; its stages: {", ".join(dict.fromkeys(s for _, _, s in lines))[:900]}')
    print(f'      at the end it says: {page.lbl_status.text()[:400]}')
    from ghost_backend.runs.quality import solver_report_text
    report = solver_report_text(meta)
    print('      the report says: ' + ' / '.join(l.strip() for l in report.splitlines() if re.search(r'fmm|multipole|linear|backend|factor', l, re.I))[:700])
    file = next(iter(sorted(folder.glob('large*.grim'))), None)
    if file is None:
        say(False, 'solve: no file was saved')
    else:
        grid = RcsGrid.load(str(file))
        rows = result['co_solved_samples']
        away = 0.
        for name in ('VV', 'HH'):
            level = {round(s['theta_inc_deg'] % 360, 6): s['rcs_linear'] for s in rows[name]}
            power = grid.rcs_power[:, 0, 0, [str(x) for x in grid.polarizations].index(name)]
            mine = np.array([level[round(a % 360, 6)] for a in grid.azimuths])
            away = max(away, float(np.abs(power - mine).max() / mine.max()))
        say(away < 1e-5, f'solve: {file.name} holds {len(grid.azimuths)} angles, its levels are the solved ones to {away:.0e}')
    say(not told, f'solve: no message box {told or ""}')

if 'cancel' in parts:
    gc.collect(); base = resident()[0]
    waits = []
    for share in (.1, .45, .8):
        enter(large, 'canceled')
        page.btn_run.click(); pause(share * took, done)
        stage = page.lbl_status.text()
        if not page.job_is_running():
            print(f'      at {100 * share:.0f} percent the solve had ended'); continue
        page.btn_cancel.click(); began = time.perf_counter()
        still = pause(300, done)
        waits.append(time.perf_counter() - began)
        say(waits[-1] < 10 and not page.job_is_running(), f'cancel: at {100 * share:.0f} percent ("{stage[:80]}"): ends after {waits[-1]:.1f} s, window still for {still:.2f} s, it says: {page.lbl_status.text()[:90]}')
    gc.collect(); left = resident()[0] - base
    say(left < 200, f'cancel: {left:.0f} MiB more than before')
    took_small, _still = solve(small, 'small')
    meta = (page.last_result or {}).get('metadata', {})
    say((folder / 'small.grim').is_file() and meta.get('mesh_convergence_certified'), f"cancel: a small body right afterward: {meta.get('dense_largest_system')} unknowns by {meta.get('linear_backend')}, {took_small:.0f} s")

if 'close' in parts:
    told.clear()
    enter(large, 'closed')
    page.btn_run.click(); pause(5)
    window.close(); pause(.3)
    say(window.isVisible() and page.job_is_running() and told, f'close: refused during the solve: {told[:1]}')
    page.btn_cancel.click() if page.btn_cancel.isEnabled() else None
    pause(120, done); told.clear()
    window.close(); pause(.3)
    say(not window.isVisible(), f'close: GRIM closes after Cancel {told or ""}')

print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.stdout.flush()
os._exit(bool(wrong))
