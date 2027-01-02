"""UPD-156 in the PO Solver tab: long runs with processes, as a person starts, follows, cancels and closes them.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-156/in_window.py [solve] [ghost] [cancel] [replace] [waiting] [others] [closed] [times]

"times" compares the time told with the time taken, and is only right while nothing else runs.
"""
import faulthandler
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 420)), exit=True)
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-073'), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028'), str(HERE.parents[1] / 'checks')]
MINE = Path(tempfile.mkdtemp(prefix='temporary-', dir=os.environ['WORK']))      # so that what a run leaves behind can be seen
tempfile.tempdir = str(MINE)
os.environ.update(TMPDIR=str(MINE), TEMP=str(MINE), TMP=str(MINE))
import numpy as np
import psutil
from PySide6.QtWidgets import QMessageBox
from by_hand import coat, looks
from hand import browse, drop, pause, read, rows
from po_method import with_boxes
from window import add, app, noise, open_window, settle, work
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.po.calculation import look_workers

told, errors, wrong = [], [], 0
for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: (told.append(str(a[2]) if len(a) > 2 else ''), QMessageBox.StandardButton.Yes)[1]))
sys.excepthook = lambda kind, value, trace: (errors.append(''.join(traceback.format_exception(kind, value, trace)[-4:])), print('WRONG', errors[-1], flush=True))
tree = Path(os.environ['TREE'])
EXAMPLE = tree / 'GRIM_Backend/po/example'


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def helpers():
    """The processes of a run that are alive (not Python's own tracker, which stays until GRIM ends)."""
    found = []
    for child in psutil.Process().children(recursive=True):
        try:
            if child.status() != psutil.STATUS_ZOMBIE and 'resource_tracker' not in ' '.join(child.cmdline()):
                found.append(child)
        except psutil.Error:
            pass
    return found


def left_behind():
    return [each.name for each in MINE.iterdir() if each.name.startswith('grim-po')]


def field(path):
    grid = RcsGrid.load(str(path))
    return grid, np.asarray(grid.rcs)


def ready(frequencies='10', azimuths='0:360:1', elevations='0:10:5', ghost=False, wait=True):
    """The example rocket with its materials, and these looks."""
    if not page.mesh.path() or Path(page.mesh.path()).name != 'rocket.exo':
        folder = work / 'mesh'
        folder.mkdir(exist_ok=True)
        for name in ('rocket.exo', 'magnetic_100mil.csv', 'dielectric_100mil.csv'):
            (folder / name).write_bytes((EXAMPLE / name).read_bytes())
        browse(page, folder / 'rocket.exo')
        order = [key.removeprefix('block/') for key in page.materials.lines()]
        coat(page, folder / 'magnetic_100mil.csv', order.index('nose')); coat(page, folder / 'dielectric_100mil.csv', order.index('fins'))
    looks(page, frequencies, azimuths, elevations)
    if page.round_body.isEnabled() and page.round_body.isChecked() != ghost:
        page.round_body.click()
    pause(.2)
    if wait:
        read(page)
        pause(30, lambda: 'Takes' in page.run_time.text())


def state_of(run):
    return next((state for number, (_box, _name, _material, state) in enumerate(rows(page)) if page.runs.runs[number] is run), 'not in the list')


def follow(run, until=lambda: False, limit=240):
    """Watch a run to its end: the states shown, the most processes, the longest time the window stood still, the seconds."""
    states, most, still, began = [], 0, 0., time.monotonic()
    while time.monotonic() - began < limit and page._running is not None and not until():
        _, longest = pause(.1, lambda: page._running is None)
        still = max(still, longest)
        shown = state_of(run)
        if not states or states[-1] != shown:
            states.append(shown)
        most = max(most, len(helpers()))
    return states, most, still, time.monotonic() - began


def start():
    before = list(page.runs.runs)
    page.solve_button.click()
    pause(20, lambda: any(run not in before for run in page.runs.runs))
    return next((run for run in page.runs.runs if run not in before), None)


def percents(states):
    return [int(found[0]) for state in states if (found := re.findall(r'(\d+)\s*%', state))]


def one(name, worth=None, **entries):
    """One run to its end, with processes or (worth) with threads only."""
    look_workers.WORTH_SECONDS = 5. if worth is None else worth
    ready(**entries)
    told_time = page.run_time.text()
    if worth is not None:
        page.runs.runs and page._remove()                       # the same settings are solved only once
        pause(.3)
    run = start()
    if run is None:
        say(False, f'{name}: did not start: {page.error.text()!r}')
        return None
    states, most, still, seconds = follow(run)
    look_workers.WORTH_SECONDS = 5.                            # for the parts after this one
    pause(1.)
    seen = percents(states)
    say(state_of(run).lower().startswith(('done', 'solved')) or Path(run.path).is_file(), f'{name}: {seconds:.1f} s, told {told_time!r}, {most} processes, last state {state_of(run)!r}, error {page.error.text() if page.error.isVisible() else ""!r}')
    say(seen == sorted(seen), f'      the percentages rise: {len(seen)} shown, {seen[:3]} … {seen[-3:]}; states {[s for s in states if "%" not in s]}')
    say(still < .5, f'      the window stood still for {still:.2f} s at most')
    say(not helpers() and not left_behind(), f'      afterward: {len(helpers())} processes, left behind {left_behind()}')
    return field(run.path), most, seconds, told_time


def same(first, second, name):
    (grid, mine), (other, theirs) = first[0], second[0]
    axes = all(np.array_equal(getattr(grid, each), getattr(other, each)) for each in ('azimuths', 'elevations', 'frequencies'))
    apart = np.abs(mine - theirs).max() / np.abs(theirs).max() if mine.shape == theirs.shape else np.inf
    say(axes and apart < 1e-12, f'{name}: with processes and with threads alone {apart:.1e} of the peak apart, the same axes {axes}, {mine.shape}')


def solve():
    fast = one('the rocket with processes')
    slow = one('the rocket with threads alone', worth=1e9)
    say(fast[1] >= 2 and slow[1] == 0, f'processes: {fast[1]} and {slow[1]}')
    same(fast, slow, 'the rocket')


def ghost():
    if not page.round_body.isEnabled():
        ready()
    fast = one('the rocket, its body by GHOST', ghost=True)
    slow = one('the same with threads alone', worth=1e9, ghost=True)
    same(fast, slow, 'the rocket with its body by GHOST')


def cancel():
    ready(elevations='0:30:1')
    for moment in (.05, .6, 1.5, 2.5, 4., 6., 9.):
        run = start()
        if run is None:
            say(False, f'canceled after {moment} s: did not start: {page.error.text()!r}'); return
        follow(run, until=lambda began=time.monotonic(): time.monotonic() - began > moment)
        at, processes = state_of(run), len(helpers())
        page.runs.select(run)
        began = time.monotonic()
        page._remove()
        shown = state_of(run)
        _, longest = pause(30, lambda: page._running is None)
        took = time.monotonic() - began
        pause(5, lambda: not helpers())
        gone = time.monotonic() - began
        say(took < 2. and not helpers() and not left_behind() and not Path(run.path).exists() and run not in page.runs.runs and longest < .5,
            f'canceled after {moment} s at {at!r} with {processes} processes: {shown!r}, over after {took:.2f} s, processes gone after {gone:.2f} s, still {longest:.2f} s, left {left_behind()}, '
            f'file {Path(run.path).exists()}, {window.status.currentMessage()!r}')
    ready(elevations='0', azimuths='0:10:1')
    run = start()
    follow(run)
    say(Path(run.path).is_file(), f'the next run is solved: {state_of(run)!r}')


def replace():
    """A run over an older file that is canceled leaves that file as it was."""
    ready(elevations='0', azimuths='0:10:1')
    run = start(); follow(run); pause(.5)
    file, before = Path(run.path), hashlib.sha256(Path(run.path).read_bytes()).hexdigest()
    page._remove(); pause(.3)
    ready(elevations='0:30:1')
    page.output.set_path(str(file)) if hasattr(page.output, 'set_path') else page.output.edit.setText(str(file))
    pause(.2)
    told.clear()
    run = start()
    say(run is not None and any('Replace it?' in each for each in told), f'GRIM asks before a file is replaced: {told}')
    follow(run, until=lambda: len(helpers()) > 1)
    pause(1.)
    page._remove(); pause(30, lambda: page._running is None); pause(.5)
    say(hashlib.sha256(file.read_bytes()).hexdigest() == before and sorted(each.name for each in file.parent.iterdir()).count(file.name) == 1, f'the older file is kept as it was; in its folder: {sorted(each.name for each in file.parent.iterdir())}')


def waiting():
    """Three runs, the first canceled in the middle: the others follow, each right."""
    runs = []
    for frequency in ('10', '9', '8'):
        ready(frequencies=frequency, wait=not runs)
        runs.append(start())
    say([state_of(run) for run in runs][1:] == ['Waiting', 'Waiting'], f'three runs: {[state_of(run) for run in runs]}')
    follow(runs[0], until=lambda: len(helpers()) > 1)
    page.runs.select(runs[0]); page._remove()
    pause(200, lambda: page._running is None and not any(run.state == 'Waiting' for run in page.runs.runs))
    pause(200, lambda: not page.job_is_running())
    pause(1.)
    say(runs[0] not in page.runs.runs and all(Path(run.path).is_file() for run in runs[1:]), f'after the first was canceled: {rows(page)}')
    say(not helpers() and not left_behind(), f'left: {len(helpers())} processes, {left_behind()}')


def others():
    """The other tabs while a run goes on."""
    ready(elevations='0:30:1')
    run = start()
    follow(run, until=lambda: len(helpers()) > 1)
    window.main_tabs.setCurrentIndex(0)
    longest = 0.
    grid, name = noise('noise')
    add(window, grid, name); settle(window, .3)
    window.table.selectRow(0); settle(window, .3)
    for each in ('azimuth_rect', 'waterfall', 'azimuth_polar', 'frequency'):
        began = time.monotonic()
        window._plot_controls_by_tab['plotting'][each].click(); settle(window, .1)
        window.plot_canvas.draw()
        longest = max(longest, time.monotonic() - began)
    say(longest < 3., f'plots during a run: {longest:.1f} s at most; the run: {state_of(run)!r}')
    window.main_tabs.setCurrentWidget(window.po_solver); pause(.3)
    say(page._running is run, f'back in the tab: {state_of(run)!r}')
    page.runs.select(run); page._remove(); pause(30, lambda: page._running is None); pause(1.)
    say(not helpers() and not left_behind(), f'left: {len(helpers())} processes, {left_behind()}')


def closing():
    """GRIM closed in a run, as main() runs it. Called by "closed" in a program of its own."""
    from PySide6.QtCore import QTimer
    from GRIM_Backend.ui.app import install_shutdown_drain
    window._confirm_python_script_close = lambda *_: True
    install_shutdown_drain(app)
    ready(elevations='0:30:1')
    run, moment = start(), float(os.environ['MOMENT'])
    began = time.monotonic()

    def first():
        print('closed at', repr(state_of(run)), 'with', len(helpers()), 'processes', flush=True)
        print('children', ' '.join(str(each.pid) for each in helpers()), flush=True)
        window.close()
        print('told', told, window.isVisible(), flush=True)
        again()

    def again():
        if window.close():
            print(f'closed for good {time.monotonic() - began - moment:.2f} s after', flush=True)
        else:
            QTimer.singleShot(200, again)

    QTimer.singleShot(int(moment * 1000), first)
    code = app.exec()
    print('event loop ended with', code, flush=True)
    raise SystemExit(code)


def closed():
    for moment in (.3, 2., 5., 8.):
        began = time.monotonic()
        environment = {**os.environ, 'MOMENT': str(moment), 'WORK': str(work / f'closed_{moment}'), 'AT_MOST': '100'}
        (work / f'closed_{moment}').mkdir()
        done = subprocess.run([sys.executable, '-W', 'ignore', __file__, 'closing'], env=environment, capture_output=True, text=True, timeout=110)
        lines = [line for line in (done.stdout + done.stderr).splitlines() if 'propagateSizeHints' not in line and 'findfont' not in line]
        children = [int(each) for line in lines if line.startswith('children') for each in line.split()[1:]]
        pause(1.)
        alive = [each for each in children if psutil.pid_exists(each)]
        folder = [str(each.relative_to(work)) for each in (work / f'closed_{moment}').rglob('grim-po*')]
        files = [str(each.name) for each in (work / f'closed_{moment}').rglob('*.grim')]
        say(done.returncode == 0 and any('closed for good' in line for line in lines) and not alive and not folder and not files,
            f'GRIM closed {moment} s into a run: ended with {done.returncode} after {time.monotonic() - began:.0f} s in all; processes left {alive}, folders {folder}, files {files}')
        for line in lines:
            print('      ', line[:300])


def times():
    """The time told and the time taken, alone on the machine."""
    pattern = re.compile(r'([\d.]+)\s*(second|minute|hour|s\b|min)')
    for entries in (dict(elevations='0'), dict(elevations='0:10:5'), dict(elevations='0', ghost=True), dict(elevations='0', frequencies='8:12:0.2'), dict(elevations='0:10:1')):
        done = one(f'{entries}', **entries)
        if done:
            found = pattern.search(done[3])
            seconds = float(found[1]) * {'s': 1, 'm': 60, 'h': 3600}[found[2][0]] if found else float('nan')
            print(f'       told {done[3]!r}, took {done[2]:.1f} s, {done[2] / seconds if seconds else float("nan"):.2f} of it', flush=True)


window = open_window(1500, 950); settle(window, .2)
window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .3)
page = with_boxes(window.po_solver.workspace)
sys.path.insert(1, str(Path(__file__).resolve().parents[2] / 'checks'))
from po_method import with_boxes
with_boxes(page)             # the "Method" list, since UPD-283
for part in sys.argv[1:] or ['solve', 'ghost', 'cancel', 'replace', 'waiting', 'others', 'closed']:
    began = time.monotonic()
    try:
        globals()[part]()
    except Exception:
        say(False, f'{part}: ' + traceback.format_exc()[-1800:])
    print(f'--- {part}: {time.monotonic() - began:.0f} s', flush=True)
print(f'=== {wrong} WRONG', flush=True)
sys.stdout.flush()
os._exit(1 if wrong else 0)
