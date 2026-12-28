"""The PO Solver tab: a run that is done takes the place of what was plotted. What is drawn is compared with the saved files at every step.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-099/runs.py alone|waiting|canceled|opened [PICTURE_FOLDER]

A finned rocket. alone: runs at other elevations, frequencies and along another axis, one after the other. waiting: three runs, and an older one is
checked meanwhile. canceled: a run that is canceled, and one whose mesh is gone. opened: results that are opened. While a run goes on, what its State
says is noted.
"""
import faulthandler
import os
import re
import shutil
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 100)), exit=True)          # says where it hangs
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-093'), str(HERE.parent / 'UPD-073'), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtWidgets import QLabel, QMessageBox, QPushButton
from hand import browse, open_results, pause, rows, set_box
from rocket import rocket
from window import open_window, settle, work
from tests.test_assembly_mesh import write_stl
from tests.test_po_solver import enter_samples
from GRIM_Backend.datasets.grid import RcsGrid

for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
errors, wrong, states, tips, rising = [], 0, set(), set(), {}
sys.excepthook = lambda kind, value, trace: (errors.append(''.join(traceback.format_exception(kind, value, trace)[-4:])), print('ERROR', errors[-1], flush=True))
part = sys.argv[1]; folder = Path(sys.argv[2]) if len(sys.argv) > 2 else None


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


began = time.monotonic(); window = open_window(1400, 860); settle(window, .2)
window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .3)
page = window.po_solver.workspace; runs, plot = page.runs, page.plot
write_stl(work / 'rocket.stl', np.concatenate(list(rocket(.3).values()))); shutil.copy(work / 'rocket.stl', work / 'gone.stl')
browse(page, work / 'rocket.stl'); page.units.setCurrentIndex(page.units.findData('meters')); pause(.2)
print('buttons and texts beside the entries that speak of steps:', [w.text()[:60] for kind in (QPushButton, QLabel) for w in page.findChildren(kind) if w.isVisible() and re.search(r'\bsteps?\b|peaks', w.text(), re.I)])


def enter(frequencies, azimuths, elevations):
    for entry, text in zip(page.axes.values(), (frequencies, azimuths, elevations)):
        enter_samples(entry, text)


def going():
    """Note what State says while a run goes on; whether any does."""
    for row, run in enumerate(runs.runs):
        if row < runs.table.rowCount() and run.state == 'Running':
            states.add(runs.table.item(row, runs.table.columnCount() - 1).text()); rising.setdefault(id(run), []).append(int(re.sub(r'\D', '', runs.table.item(row, runs.table.columnCount() - 1).text()) or -1)); tips.add(re.sub(r'\d+', 'N', runs.table.item(row, runs.table.columnCount() - 1).toolTip())[:60])
    return page.job_is_running()


def solve(wait=True):
    page.solve_button.click()
    if wait:
        pause(90, lambda: not going()); pause(.3)


def drawn(wanted, text):
    """Are the lines in the picture those of these runs at the chosen cut, read from the files by myself?"""
    plot.canvas.draw(); along, chosen = plot.along.currentData(), plot._chosen(); axes = plot.figure.axes[0] if plot.figure.axes else None
    lines = [] if axes is None else [(np.asarray(l.get_xdata(), float), np.asarray(l.get_ydata(), float)) for l in axes.lines if l is not plot._cursor]
    expected, cut = [], {k: round(float(v), 6) for k, v in chosen.items()}
    for run in wanted:
        grid = RcsGrid.load(str(run.path)); axis = dict(frequencies=np.asarray(grid.frequencies, float), azimuths=np.asarray(grid.azimuths, float), elevations=np.asarray(grid.elevations, float))
        place = {k: np.flatnonzero(np.isclose(axis[k], v)) for k, v in chosen.items()}
        if any(not len(p) for p in place.values()):
            return say(False, f'{text}: {run.name} was not solved at the cut {cut}')
        for name in plot.polarization.currentData():
            index = [slice(None) if k == along else int(place[k][0]) for k in ('azimuths', 'elevations', 'frequencies')]
            with np.errstate(divide='ignore'):
                expected.append((axis[along], 20 * np.log10(np.abs(grid.rcs[(*index, list(grid.polarizations).index(name))]))))
    fits = lambda one, other: len(one[0]) == len(other[0]) and np.allclose(one[0], other[0]) and np.allclose(np.where(np.isfinite(one[1]), one[1], -999), np.where(np.isfinite(other[1]), other[1], -999), atol=2e-3)
    say(len(lines) == len(expected) and all(any(fits(e, l) for l in lines) for e in expected) and [r.plotted for r in runs.runs] == [r in wanted for r in runs.runs],
        f"{text}: along {along} at {cut}, {len(lines)} lines of {[run.name for run in wanted]}, checked {[row[0] for row in rows(page)]}{', note: ' + plot.readout.text() if plot.readout.text() else ''}")


TURN = '0:345:15'
if part == 'alone':
    enter('2, 3', TURN, '0'); solve(); drawn(runs.runs[-1:], 'the first run')
    enter('2, 3', TURN, '15'); solve(); drawn(runs.runs[-1:], 'a run at another elevation')
    enter('5', '-180:180:30', '15, 30'); solve(); drawn(runs.runs[-1:], 'a run at another frequency, two elevations, azimuths from -180')
    enter('2', '90', '0:40:5'); solve(); drawn(runs.runs[-1:], 'a run along the elevation')
    enter('1:5:0.5', '45', '0'); solve(); drawn(runs.runs[-1:], 'a run along the frequency')
    if folder is not None:
        folder.mkdir(parents=True, exist_ok=True); window.grab().save(str(folder / 'runs.png'))
    one, two = runs.runs[:2]; set_box(page, runs.runs[4], False); pause(.1); set_box(page, one); pause(.2); drawn([one], 'an old run checked by hand, alone')
    set_box(page, two); pause(.2); print('   both of elevation 0 and 15 checked:', plot.at['elevations'][1].currentText(), '| said:', plot.readout.text(), '| drawn:', len(plot.curves()[0]))
    print('   what the marks beside "Done" say:', {re.sub(r'\s+', ' ', runs.table.item(row, runs.table.columnCount() - 1).toolTip())[:300] for row in range(len(runs.runs))})
else:
    enter('2, 3', TURN, '0'); solve(); drawn(runs.runs[-1:], 'the first run'); one = runs.runs[0]
if part == 'waiting':
    enter('1:4:0.1', TURN, '5'); solve(wait=False); pause(.05)
    for elevation in ('10', '20'):
        enter('3', TURN, elevation); solve(wait=False); pause(.05)
    print('   State of the four:', [row[3] for row in rows(page)])
    pause(60, lambda: going() and sum(run.state == 'Done' for run in runs.runs) >= 2); set_box(page, one); print('   the first one checked while', [row[3] for row in rows(page)]); pause(90, lambda: not going()); pause(.3)
    drawn(runs.runs[-1:], 'three in a row, an older one checked meanwhile')
if part == 'canceled':
    before = [run for run in runs.runs if run.plotted]; enter('3', '0:359.5:0.5', '0:80:2'); solve(wait=False); pause(20, lambda: going() and runs.runs[-1].percent > 5)
    seen = [button for button in page.findChildren(QPushButton) if button.isVisible() and button.isEnabled()]; cancel = next((b for b in seen if re.search('cancel|stop', b.text() + b.toolTip() + b.accessibleName(), re.I)), None)
    print('   while it goes on:', rows(page)[-1], '| cancel with', repr(cancel.text()) if cancel else [b.text() for b in seen]); cancel and cancel.click(); pause(30, lambda: not going()); pause(.3); drawn(before, f'after a canceled run {rows(page)[-1][1:]}')
    browse(page, work / 'gone.stl'); enter('2, 3', TURN, '0'); enter('1:4:0.1', TURN, '5'); solve(wait=False); pause(.05); enter('3', TURN, '30'); solve(wait=False); (work / 'gone.stl').unlink(); pause(90, lambda: not going()); pause(.3)
    done = [run for run in runs.runs if run.state == 'Done']; print('   the mesh is taken away while two runs wait:', [row[1:] for row in rows(page)][-2:]); drawn(done[-1:], 'after a run that had no mesh anymore')
if part == 'opened':
    enter('2, 3', TURN, '15'); solve(); second = runs.runs[1]; kept = [str(run.path) for run in runs.runs]
    copy = work / 'opened.grim'; shutil.copy(kept[1], copy); open_results(page, copy); pause(.5)
    drawn([second, runs.runs[-1]], 'a result that is opened stands beside the last run'); drawn_at = {k: round(float(v), 4) for k, v in plot._chosen().items()}
    other = work / 'other.grim'; shutil.copy(kept[0], other); open_results(page, other); pause(.5)
    print('   a result at another elevation is opened:', [(row[0], row[1]) for row in rows(page)], 'at', {k: round(float(v), 4) for k, v in plot._chosen().items()}, '| said:', plot.readout.text())
    say(any(each[0] is runs.runs[-1] for each in plot.curves()[0]), 'a result at another elevation that is opened is drawn')
print(f'   ({time.monotonic() - began:.0f} s)'); say(states and all(re.fullmatch(r'\d+%', text) for text in states), f'State while running: {len(states)} texts, such as {sorted(states)[:6]}; at the pointer: {sorted(tips)[:4]}')
say(all(one <= two for each in rising.values() for one, two in zip(each, each[1:])), f'the percentage never goes back; the last ones seen: {[each[-1] for each in rising.values()]}')
say(not errors, f'errors that the window met: {errors[:1]}')
print('ALL RIGHT' if not wrong else f'{wrong} WRONG'); sys.stdout.flush(); os._exit(0)
