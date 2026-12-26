"""The list of runs in the PO Solver tab: does each run solve what was entered when Solve was pressed, whatever happens until it is its turn?

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-073/tab_runs.py [entered,changed,stopped,again,names,plotted,shown,assembly,closed,kept,blocks,dropped,once,moment]

Every result file is compared with a call of the solver itself with the settings that a person had entered.
entered:  six runs, each with entries of its own that are changed as soon as Solve is pressed.
changed:  a mesh, a coating or the result's own file changes, or is gone, while its run waits.
stopped:  runs canceled while they wait and while they are solved, at many moments; no file may stay, and the others go on.
again:    "Use these settings" for runs of this window and for opened files; solved again they must give the same result.
names:    the names that the tab proposes, the folder, letters that a file name can't hold.
plotted:  ticks, colors and curves against the files, and what is read off at the pointer.
shown:    "Show in Plotting": the datasets, their selection and the curves there; no file twice; a file that was solved again.
assembly: "Use as the body in Assembly" takes the marked run, not the plotted one.
closed:   GRIM is closed while one run is solved and others wait.
kept:     the entries come back in the next GRIM; a mesh that is gone; settings that nobody can read.
blocks:   after a mesh with a coated block a plain mesh, its settings used again, and the next start: no word about other blocks.
dropped:  meshes, results, other files, and all of them together, dropped on the tab and on the fields in it.
moment:   a click, a check mark or Solve in the moment when a new mesh has just been read, and the tab has not looked at it yet.
once:     a file that comes from a solve, a dialog and a drop is one file: in the list of runs, among the last meshes, and in Plotting.
"""
import os
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from hand import browse, coat, coat_part, drop, enter, entered, looks, mark, mock, open_results, pause, read, rows, set_box


def cut_of(plot):
    """The axis that the plot runs along, and what is chosen for the others."""
    if hasattr(plot, 'cut'):
        return plot.cut()
    return {'along': plot.along.currentData(), 'samples': {
        'polarizations': list(plot.polarization.currentData() or ()), **{key: [value] for key, value in plot._chosen().items()}}}


from window import app, open_window, settle, work
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.integrations.ghost import load_ghost_module
from tests.test_assembly_features import box, write_stl
from tests.test_assembly_surface_files import CORNERS, QUADS, write_exodus

parts = sys.argv[1].split(',') if len(sys.argv) > 1 else ['entered', 'changed', 'stopped', 'again', 'names', 'plotted', 'shown', 'assembly', 'closed', 'kept', 'blocks', 'dropped', 'once', 'moment']
solver, wrong = load_ghost_module('ghost_backend.assembly.mesh_estimate').estimate_body_from_mesh, 0
HEAD = 'frequency_hz,resistance_ohm,reactance_ohm\n'
answers, said = [], []
for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, _kind=kind, **k: said.append((_kind, a[2])) or (answers.pop(0) if answers else QMessageBox.StandardButton.Yes)))


def same(path, file):
    return bool(path) and Path(path) == Path(file)


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def ellipsoid(size, times):
    corner = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
    t = np.array([corner[list(f)] for f in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5))])
    for _ in range(times):
        a, b, c = np.moveaxis(t, 1, 0); ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        t = np.concatenate([np.stack(x, 1) for x in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return t / np.linalg.norm(t, axis=2, keepdims=True) * size


write_stl(work / 'box.stl', box((1., 3., .5))); write_stl(work / 'body.stl', ellipsoid([.3, 1., .2], 3)); write_stl(work / 'slow.stl', ellipsoid([.5, 2., .4], 6))
write_stl(work / 'front.stl', box((1., 3., .5))[np.isclose(box((1., 3., .5))[..., 1].min(axis=1), 1.5)])
(work / 'ram.csv').write_text(HEAD + '1e9,100,140\n9e9,140,160\n'); (work / 'foam.csv').write_text(HEAD + '1e9,377,0\n9e9,300,20\n')
top = [4, 5, 6, 7]
write_exodus(work / 'blocks.exo', (CORNERS - .5) * [.4, 1., .2], [(1, 'SHELL4', np.array([list(QUADS[side]) for side in (0, 2, 4, 1)])), (2, 'SHELL4', np.array([top, list(QUADS[3])]))], ['hull', 'nose'])
window = None


def fresh(mesh='', *texts, units='meters'):
    """A new GRIM with nothing remembered, on the PO Solver tab, with this mesh and these looks."""
    global window
    if window is not None:
        window.po_solver.request_cancel(); pause(20, lambda: not window.po_solver.job_is_running()); window.close(); window.deleteLater(); pause(.1)
    (work / 'grim.ini').unlink(missing_ok=True)
    return again(mesh, *texts, units=units)


def again(mesh='', *texts, units='meters'):
    global window
    window = open_window(1500, 860); settle(window, .1)
    window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .1)
    page = window.po_solver.workspace
    if mesh:
        browse(page, work / mesh, wait=False)
        page.units.setCurrentIndex(page.units.findData(units))
        looks(page, *texts); read(page)
    return page


def error(page):
    return page.error.text() if page.error.isVisible() else ''


def done(page, seconds=60):
    """Wait for all runs."""
    return pause(seconds, lambda: not page.job_is_running())[0]


def direct(name, **settings):
    """The solver itself, without the tab; the levels of its file."""
    file = work / 'direct' / f'{name}.grim'
    file.parent.mkdir(exist_ok=True); file.unlink(missing_ok=True)
    solver(**dict(dict(coating='', coated_area='', block_coatings={}, bounces=None, flip_normals=False, elevations_deg=(0.,)), **settings), output_grim=str(file))
    return RcsGrid.load(str(file))


def apart(file, grid):
    """The largest difference of the complex fields, in terms of the largest one; inf when the axes differ."""
    own = RcsGrid.load(str(file))
    for axis in ('azimuths', 'elevations', 'frequencies'):
        if np.shape(getattr(own, axis)) != np.shape(getattr(grid, axis)) or not np.allclose(getattr(own, axis), getattr(grid, axis)):
            return np.inf
    return float(np.abs(own.rcs - grid.rcs).max() / np.abs(grid.rcs).max())


every = lambda start, stop, step: tuple(float(value) for value in np.arange(start, stop + step / 2, step))

if 'entered' in parts:
    page = fresh('box.stl', '3', '0:350:10', '0')
    wanted = []

    def add(name, **settings):
        page.solve_button.click()
        wanted.append((name, settings))
        if error(page):
            print('     ', error(page))

    mesh = str(work / 'box.stl')
    add('box_po', mesh=mesh, units='meters', frequencies_ghz=(3.,), azimuths_deg=every(0, 350, 10))
    looks(page, '2, 4', '0:180:20', '0, 30'); coat(page, work / 'ram.csv')
    add('box_po_ram', mesh=mesh, units='meters', frequencies_ghz=(2., 4.), azimuths_deg=every(0, 180, 20), elevations_deg=(0., 30.), coating=str(work / 'ram.csv'))
    coat_part(page, work / 'front.stl'); pause(5, lambda: not page._look.isActive()); page.units.setCurrentIndex(page.units.findData('inches'))
    add('box_po_front_ram', mesh=mesh, units='inches', frequencies_ghz=(2., 4.), azimuths_deg=every(0, 180, 20), elevations_deg=(0., 30.), coating=str(work / 'ram.csv'), coated_area=str(work / 'front.stl'))
    page.whole_button.click(); coat(page, ''); page.advanced.set_bounces(1); page.units.setCurrentIndex(page.units.findData('meters')); looks(page, '3', '0:350:10', '0')
    add('box_po_2', mesh=mesh, units='meters', frequencies_ghz=(3.,), azimuths_deg=every(0, 350, 10), bounces=1)
    browse(page, work / 'blocks.exo', wait=False); page.advanced.set_bounces(None); read(page); coat(page, work / 'foam.csv', 1)
    add('blocks_po_foam', mesh=str(work / 'blocks.exo'), units='meters', frequencies_ghz=(3.,), azimuths_deg=every(0, 350, 10), block_coatings={'hull': '', 'nose': str(work / 'foam.csv')})
    coat(page, work / 'ram.csv', 0); looks(page, '5', '-20:20:5', '-10')
    add('blocks_po_ram_foam', mesh=str(work / 'blocks.exo'), units='meters', frequencies_ghz=(5.,), azimuths_deg=every(-20, 20, 5), elevations_deg=(-10.,), block_coatings={'hull': str(work / 'ram.csv'), 'nose': str(work / 'foam.csv')})
    browse(page, work / 'body.stl', wait=False); coat(page, ''); looks(page, '1', '0, 90', '80')           # nothing of this belongs to the runs
    print('      the list:', '; '.join(' | '.join(row[1:]) for row in rows(page)))
    ended = done(page)
    say(ended and [row[1] for row in rows(page)] == [name for name, _settings in wanted] and all(row[3] == 'Done' for row in rows(page)), f'six runs one after the other: {[row[1:] for row in rows(page)] if not ended else "all done, in this order"}')
    for name, settings in wanted:
        off = apart(work / f'{name}.grim', direct(name, **settings))
        say(off < 1e-9, f'{name}: {off:.1e} beside the solver with what was entered when Solve was pressed')

if 'changed' in parts:
    for what in ('mesh', 'mesh, before the first starts', 'mesh is gone', 'coating', 'part', 'a file of that name appears', 'the file to be replaced is another one', 'nothing'):
        for file, content in (('b.stl', box((1., 3., .5))), ('p.stl', box((1., 3., .5))[np.isclose(box((1., 3., .5))[..., 1].min(axis=1), 1.5)])):
            write_stl(work / file, content)
        (work / 'c.csv').write_text((work / 'ram.csv').read_text())
        for old in work.glob('b_po*.grim'):
            old.unlink()
        page = fresh('slow.stl', '3', '0:359:0.5', '0')
        page.solve_button.click()
        browse(page, work / 'b.stl'); looks(page, '3', '0:350:10', '0'); coat(page, work / 'c.csv')
        if what == 'part':
            coat_part(page, work / 'p.stl'); pause(5, lambda: not page._look.isActive())
        if 'replaced' in what:
            (work / 'mine.grim').write_bytes(b'an older file'); page.output.edit.setText('mine'); page.output.edit.textEdited.emit('mine')
        page.solve_button.click()
        run = page.runs.runs[-1]
        output = Path(run.path)
        waits = run.state == 'Waiting'
        time.sleep(.02)
        if what.startswith('mesh') and 'gone' not in what:
            write_stl(work / 'b.stl', box((1., 2., .5)))
        elif 'gone' in what:
            (work / 'b.stl').unlink()
        elif what == 'coating':
            (work / 'c.csv').write_text((work / 'foam.csv').read_text())
        elif what == 'part':
            write_stl(work / 'p.stl', box((1., 3., .5))[:2])
        elif 'appears' in what:
            output.write_bytes(b'precious')
        elif 'replaced' in what:
            output.write_bytes(b'precious, and longer')
        first = page.runs.runs[0]
        mark(page, first); page.runs.remove_button.click()
        done(page)
        kept = output.read_bytes()[:8] == b'precious' if output.is_file() else None
        if what == 'nothing':
            say(waits and run.state == 'Done' and apart(output, direct('b', mesh=str(work / 'b.stl'), units='meters', frequencies_ghz=(3.,), azimuths_deg=every(0, 350, 10), coating=str(work / 'c.csv'))) < 1e-9, f'nothing changes while it waits: {run.state}')
        else:
            say(waits and run.state == 'Failed' and kept in (None, True) and 'has changed since' in error(page), f'{what} changes while its run waits: {run.state}, {error(page)!r}' + ('' if kept is None else f', the file is {"kept" if kept else "LOST"}'))
        if what in ('mesh', 'coating', 'part'):                     # as the tab advises: use these settings, then Solve
            mark(page, run); page.runs.use_button.click(); read(page)
            told = error(page)
            page.solve_button.click(); done(page)
            coated = dict(coating=str(work / 'c.csv'), **(dict(coated_area=str(work / 'p.stl')) if what == 'part' else {}))
            last = page.runs.runs[-1]
            off = apart(last.path, direct('b', mesh=str(work / 'b.stl'), units='meters', frequencies_ghz=(3.,), azimuths_deg=every(0, 350, 10), **coated)) if last.state == 'Done' else np.inf
            say(off < 1e-9, f'      then "Use these settings" and Solve: {last.name} {last.state}, {off:.1e} beside the solver {told!r}')

if 'stopped' in parts:
    page = fresh('slow.stl', '3', '0:359.5:0.5', '0')
    rng, moments = np.random.default_rng(3), []
    for number in range(14):
        files = set(work.glob('*')) | {work / 'grim.ini'}
        for _ in range(3):
            page.solve_button.click(); enter(page, 'frequencies_ghz', f'{rng.uniform(1, 5):.3f}')
        names = [run.name for run in page.runs.runs]
        pause(float(rng.choice([0., .01, .1, .3, .6, 1.])))
        order = list(rng.permutation(3))
        for each in order[:2]:
            run = next((run for run in page.runs.runs if run.name == names[each]), None)
            if run is not None:
                moments.append(run.state); mark(page, run); page.runs.remove_button.click()
        kept = names[order[2]]
        page.runs.select(next(run for run in page.runs.runs if run.name == kept))
        page.request_cancel()                                       # the third one, as when GRIM is closed
        ended = done(page, 20)
        new = {file.name for file in set(work.glob('*')) - files}
        solved = {Path(run.path).name for run in page.runs.runs if run.state == 'Done'}
        if not ended or new != solved or any(run.state != 'Done' for run in page.runs.runs):
            say(False, f'round {number}: new files {sorted(new)}, the list {[row[1:] for row in rows(page)]}'); break
        for run in list(page.runs.runs):
            mark(page, run); page.runs.remove_button.click(); Path(run.path).unlink()
    say(True, f"42 runs stopped at any moment ({', '.join(f'{moments.count(state)} {state}' for state in sorted(set(moments)))} when it was pressed): no file stays")
    looks(page, '3', '0:350:10', '0')                               # the tab goes on as before
    page.solve_button.click(); done(page)
    last = page.runs.runs[-1]
    say(last.state == 'Done' and apart(last.path, direct('after', mesh=str(work / 'slow.stl'), units='meters', frequencies_ghz=(3.,), azimuths_deg=every(0, 350, 10))) < 1e-9, f'and the next run is right: {last.name} {last.state}')

if 'again' in parts:
    cases = [('blocks.exo', 'meters', ('2, 4', '-30:30:5', '0, 15'), None, {1: 'foam.csv'}, ''), ('box.stl', 'inches', ('3', '0, 10, 33', '0'), 1, {0: 'ram.csv'}, 'front.stl'), ('body.stl', 'millimeters', ('8:10:0.5', '0:315:45', '-5'), 3, {}, '')]
    page = fresh(); solved = []
    for mesh, units, texts, bounces, coats, part in cases:
        browse(page, work / mesh, wait=False); page.units.setCurrentIndex(page.units.findData(units)); looks(page, *texts); page.advanced.set_bounces(bounces); read(page)
        page.set_area('')
        for line in range(len(page.materials.lines())):
            coat(page, work / coats[line] if line in coats else '', line)
        if part:
            coat_part(page, work / part); pause(5, lambda: not page._look.isActive())
        page.solve_button.click(); done(page)
        if error(page):
            print('     ', error(page))
        solved.append(page.runs.runs[-1])
    files = [Path(run.path) for run in solved]
    for where in ('in the same GRIM', 'opened in a new GRIM'):
        if where != 'in the same GRIM':
            page = fresh(); open_results(page, *files); solved = list(page.runs.runs)
        for number in (1, 2, 0, 1):
            run, file = solved[number], files[number]
            mark(page, run); page.runs.use_button.click(); read(page)
            told = error(page)
            page.solve_button.click(); done(page)
            last = page.runs.runs[-1]
            off = apart(last.path, RcsGrid.load(str(file))) if last.state == 'Done' and last is not run else np.inf
            say(off < 1e-9 and not told, f'{where}: "Use these settings" of {file.name}, then Solve: {last.name}, {off:.1e} apart {told or error(page)}')

if 'names' in parts:
    page = fresh('box.stl', '3', '0, 90', '0')
    steps, name = [], lambda: page.output.edit.text()
    write = lambda text: (page.output.edit.setText(text), page.output.edit.textEdited.emit(text))
    steps.append(('a mesh', name(), 'box_po'))
    coat(page, work / 'ram.csv'); steps.append(('coated', name(), 'box_po_ram')); coat(page, '')
    (work / 'box_po.grim').write_bytes(b'x'); (work / 'box_po_2.grim').write_bytes(b'x')
    coat(page, work / 'ram.csv'); coat(page, ''); steps.append(('two files are there', name(), 'box_po_3'))
    page.solve_button.click(); steps.append(('one more waits or is solved', name(), 'box_po_4')); done(page)
    write('mine'); page.solve_button.click(); steps.append(('after a name of my own', name(), 'mine_2')); done(page)
    write(''); steps.append(('my name is deleted', name(), 'box_po_4'))
    for what, got, wanted in steps:
        say(got == wanted, f'{what}: {got}')
    other = work / 'other folder'; other.mkdir(exist_ok=True)
    with mock.patch.object(QFileDialog, 'getExistingDirectory', return_value=str(other)):
        page.output.button.click()
    say(page.output.path() == str(other / 'box_po.grim'), f'another folder: {page.output.path().replace(str(work), "")}')
    page.solve_button.click(); done(page)
    say((other / 'box_po.grim').is_file() and Path(page.output.path()).parent == other, f'the result is there, and the next name is {name()}')
    for text in ('a/b', 'a\\b', 'x:y', 'what?', '..', '.', ' ', 'nul', 'ends with dot.', 'ends with space ', 'Üben ß 試験', 'x' * 300, '-rf', '$HOME', 'a.grim', 'A.GRIM', '"quoted"'):
        last, before = page.runs.runs[-1], set(work.rglob('*.[gG]*'))
        write(text); page.solve_button.click(); done(page)
        new = sorted(str(file.relative_to(work)) for file in set(work.rglob('*.[gG]*')) - before)
        added = page.runs.runs[-1] is not last
        kept = added and page.runs.runs[-1].state == 'Done' and Path(page.runs.runs[-1].path).is_file()
        good = kept and len(new) <= 1 and Path(page.runs.runs[-1].path).parent == other or not new and bool(error(page))
        told = new[0][:80] if new else error(page)[:160] or 'the file that has this name on Windows'
        say(good, f'the name {text[:20]!r}{"…" if len(text) > 20 else ""}: {told!r}')

if 'plotted' in parts:
    page = fresh('body.stl', '2, 3, 4', '0:355:5', '0, 20')
    for number in range(7):
        looks(page, (f'2, 3, 4, {5.1 + number / 2}', f'3, 5, {5.1 + number / 2}', f'4, {5.1 + number / 2}')[number % 3], ('0:355:5', '-90:90:3', '0:350:10')[number % 3], ('0, 20', '0', '20')[number % 3]); coat(page, ('', work / 'ram.csv', work / 'foam.csv')[number % 3]); page.solve_button.click()
        if error(page):
            print('     ', error(page))
    done(page)
    runs = page.runs.runs
    grids = {run: RcsGrid.load(run.path) for run in runs}
    plotted = [run for run in runs if run.plotted]
    say(plotted in (runs[2:], runs[-1:]), f'seven runs solved: the last one is plotted, or before UPD-099 the last five, {[row[0] for row in rows(page)]}')
    rng, compared, most = np.random.default_rng(1), 0, 0.
    for _ in range(60):
        run = runs[rng.integers(len(runs))]
        set_box(page, run, bool(rng.integers(2)))
        for choice in (page.plot.along, page.plot.polarization, *(choice for _label, choice in page.plot.at.values())):
            if choice.count() and rng.random() < .4:
                choice.setCurrentIndex(int(rng.integers(choice.count()))); choice.activated.emit(choice.currentIndex())
        pause(.02)
        now = [run for run in runs if run.plotted]
        if [row[0] for row in rows(page)] != [run.plotted for run in runs] or len(now) > 5 or len({run.slot for run in now}) != len(now):
            say(False, f'ticks {rows(page)}, colors {[run.slot for run in now]}'); break
        cut = cut_of(page.plot)
        lines = page.plot.figure.axes[0].get_lines()[:-1] if page.plot.figure.axes else []           # the last one is that at the pointer
        expected = []
        for run in now:
            grid = grids[run]
            axes = {key: np.asarray(getattr(grid, key), float) for key in ('azimuths', 'elevations', 'frequencies')}
            fixed = {key: float(np.atleast_1d(cut['samples'][key])[0]) for key in axes if key != cut['along']}
            if any(not np.isclose(axes[key], value).any() for key, value in fixed.items()):
                continue
            for name in cut['samples']['polarizations']:
                place = tuple(slice(None) if key == cut['along'] else int(np.argmin(np.abs(axes[key] - fixed[key]))) for key in ('azimuths', 'elevations', 'frequencies'))
                expected.append((axes[cut['along']], 10 * np.log10(np.asarray(grid.rcs_power, float)[(*place, list(map(str, grid.polarizations)).index(name))])))
        if len(expected) != len(lines):
            say(False, f'{len(lines)} curves for {len(expected)} in the files at {cut["along"]}'); break
        for line, (samples, levels) in zip(lines, expected):
            if len(line.get_xdata()) != len(samples) or not np.allclose(line.get_xdata(), samples):
                say(False, 'a curve with other samples than its file'); break
            most = max(most, float(np.abs(np.asarray(line.get_ydata()) - levels).max())); compared += 1
    say(most < 1e-3 and compared > 60, f'60 changes of check marks and cuts: {compared} curves at most {most:.1e} dB beside their files, each run with a color of its own')

if 'shown' in parts:
    page = fresh('body.stl', '2, 3', '0:355:5', '0')
    for coating in ('', work / 'ram.csv'):
        coat(page, coating); page.solve_button.click()
    done(page)
    runs = page.runs.runs
    for run in runs:
        set_box(page, run)

    def shown(what, count):
        """Press the button, and compare what Plotting then draws."""
        cut = cut_of(page.plot)
        curves = [(np.asarray(line.get_xdata(), float), np.asarray(line.get_ydata(), float)) for line in page.plot.figure.axes[0].get_lines()[:-1]]
        window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .1)
        page.plotting_button.click()
        pause(20, lambda: not window._po_handover._timer.isActive() and not window._background_job_active()); settle(window, .3)
        axes = window.plot_figure.axes[0] if window.plot_figure.axes else None
        drawn = [(np.asarray(line.get_xdata(), float), np.asarray(line.get_ydata(), float)) for line in axes.get_lines() if len(line.get_xdata()) > 2] if axes else []
        chosen = sorted(index.row() for index in window.table.selectionModel().selectedRows())
        files = [window.table.item(row, 1).text() for row in range(window.table.rowCount())]
        gaps = []
        for x, y in curves:
            gaps.append(min((np.abs(np.interp(x, u, v) - y).max() for u, v in drawn if len(u) == len(x) and np.allclose(np.sort(u), x)), default=np.inf))
        say(window.main_tabs.currentIndex() == 0 and len(drawn) == len(curves) and max(gaps) < .01 and window.table.rowCount() == count,
            f'{what}: {len(drawn)} curves for {len(curves)}, at most {max(gaps, default=np.inf):.1e} dB apart; datasets {files}, marked {chosen}')
        window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .1)

    shown('two runs', 2)
    shown('once more', 2)
    page.plot.along.setCurrentIndex(page.plot.along.findData('azimuths')); page.plot.at['frequencies'][1].setCurrentIndex(1); page.plot.polarization.setCurrentIndex(page.plot.polarization.findText('HH'))
    shown('at another frequency, HH', 2)
    page.plot.polarization.setCurrentIndex(0)
    shown('VV and HH', 2)
    set_box(page, runs[0], False)
    shown('one run', 2)
    # The same name solved again with another shape: the new result must be drawn.
    browse(page, work / 'box.stl'); coat(page, ''); looks(page, '2, 3', '0:355:5', '0')
    page.output.edit.setText(runs[0].name); page.output.edit.textEdited.emit(runs[0].name)
    for run in list(page.runs.runs):
        set_box(page, run, False)
    page.solve_button.click(); done(page)
    shown('the first file, solved again with another body', 3)
    # A result that was loaded in Plotting by hand before.
    page = fresh('body.stl', '2, 3', '0:355:5', '0')
    page.solve_button.click(); done(page)
    window._handle_files_dropped([page.runs.runs[0].path]); settle(window, .4)
    before = window.table.rowCount()
    page.plotting_button.click(); pause(20, lambda: not window._po_handover._timer.isActive() and not window._background_job_active()); settle(window, .3)
    print(f'      a result that was loaded in Plotting by hand: {before} dataset, {window.table.rowCount()} after "Show in Plotting"')

if 'assembly' in parts:
    page = fresh('body.stl', '2, 3', '0:355:5', '0')
    for mesh in ('body.stl', 'box.stl'):
        browse(page, work / mesh); page.solve_button.click()
    done(page)
    panel = window.feature_assembly_panel
    for number in (0, 1):
        set_box(page, page.runs.runs[1 - number]); set_box(page, page.runs.runs[number], False)
        mark(page, page.runs.runs[number]); page.assembly_button.click(); pause(20, lambda: not panel.job_is_running() and not panel._geometry_preview_timer.isActive())
        got = Path(panel.base_picker.path()).name, Path(panel.surface_picker.path()).name
        say(got == (('body_po.grim', 'body.stl'), ('box_po.grim', 'box.stl'))[number], f'the run {page.runs.runs[number].name} is marked, the other one plotted: Assembly has {got}')
        window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .1)

if 'closed' in parts:
    page = fresh('slow.stl', '3', '0:359.5:0.5', '0')
    for frequency in '345':
        enter(page, 'frequencies_ghz', frequency); page.solve_button.click()
    pause(.6); said.clear()
    states, closed = [row[3] for row in rows(page)], window.close()
    say(not closed and window.isVisible() and said, f'closed with the runs {states}: {said[-1][1] if said else "no word"}')
    began = time.monotonic(); done(page, 30)
    say(time.monotonic() - began < 5 and not list(work.glob('slow_po*')), f'all ended {time.monotonic() - began:.1f} s later, and left no file: {[file.name for file in work.glob("slow_po*")]}')
    say(window.close(), 'then GRIM closes')
    window = None

if 'kept' in parts:
    page = fresh('blocks.exo', '2, 4', '-30:30:5', '0, 15', units='millimeters')
    coat(page, work / 'foam.csv', 1); page.advanced.set_bounces(2)
    page.solve_button.click(); done(page)
    before = page.entries(); window.close(); window = None
    page = again(); read(page)
    say(page.entries() == before and page.materials.materials() == {'hull': None, 'nose': str(work / 'foam.csv')}, f'the entries come back: {page.mesh_size.text()}, {[row[1] for row in page.materials.lines().values()]}, name {page.output.edit.text()}' + ''.join(f'; {key}: {before[key]!r} became {value!r}' for key, value in page.entries().items() if value != before[key]))
    say(not page.job_is_running() and not page.runs.runs, 'and nothing is solved by itself')
    window.close(); window = None
    shutil.move(work / 'blocks.exo', work / 'moved.exo')
    page = again(); read(page)
    say(not page.mesh.path() and not error(page) and page.axes['frequencies_ghz'].samples() == (2., 4.), f'the mesh is gone: the looks stay, mesh {page.mesh.path()!r}, message {error(page)!r}, the list offers {[page.mesh.choice.itemText(row) for row in range(page.mesh.choice.count())]}')
    shutil.move(work / 'moved.exo', work / 'blocks.exo')
    good = QSettings(str(work / 'grim.ini'), QSettings.IniFormat).value('po-solver/entries-v1')
    window.close(); window = None
    for text in ('', 'nonsense', '[]', '{}', 'null', '3', good[:len(good) // 2], good.replace('millimeters', 'miles'), good.replace('"bounces": 2', '"bounces": "x"'), good.replace('"looks": {', '"looks": {"no_such_axis": [0, "", "", "", ""], '),
                 good.replace('[0, "2, 4"', '["a", 7'), good.replace('"recent": {', '"recent": {"": null, ')):
        keeper = QSettings(str(work / 'grim.ini'), QSettings.IniFormat); keeper.setValue('po-solver/entries-v1', text); keeper.sync(); del keeper
        page = again(); read(page)
        if page is None:
            say(False, f'settings {text[:40]!r}: no tab'); continue
        browse(page, work / 'box.stl'); page.units.setCurrentIndex(page.units.findData('meters')); looks(page, '3', '0, 90', '0'); coat(page, ''); page.solve_button.click(); done(page)
        fine = page.runs.runs and page.runs.runs[-1].state == 'Done'
        if not fine:
            say(False, f'settings {text[:60]!r}: {error(page)}')
        window.close(); window = None
    say(True, 'twelve kinds of broken settings: the tab opens and solves')

if 'blocks' in parts:
    hint = lambda: page.area_hint.text() if page.area_hint.isVisible() else ''
    page = fresh('blocks.exo', '3', '0:350:10', '0'); coat(page, work / 'foam.csv', 1); page.solve_button.click(); done(page)
    browse(page, work / 'box.stl'); coat(page, work / 'ram.csv'); page.solve_button.click(); done(page)
    say(not hint() and not error(page) and rows(page)[-1][3] == 'Done', f'a mesh with a coated block, then a plain one: {hint() or error(page) or "solved"}')
    mark(page, page.runs.runs[1]); page.runs.use_button.click(); read(page)
    say(not hint(), f'the settings of the plain one used again: {hint() or "no word"}')
    count = len(page.runs.runs); looks(page, '3', '0:350:5', '0'); page.solve_button.click(); done(page)
    say(len(page.runs.runs) == count + 1, f'the first Solve after that: {error(page) or "solved"}')
    window.close(); window = None
    page = again(); read(page)
    say(not hint(), f'the next start of GRIM, with {Path(page.mesh.path()).name}: {hint() or "no word"}')
    looks(page, '3', '0:350:2', '0'); page.solve_button.click(); done(page)
    say(len(page.runs.runs) == 1, f'the first Solve there: {error(page) or "solved"}')

if 'moment' in parts:
    raised, before = [], sys.excepthook
    sys.excepthook = lambda kind, value, tb: raised.append(f'{kind.__name__} {value}')
    page = fresh('blocks.exo', '3', '0:350:10', '0'); page.solve_button.click(); done(page)
    acts = {'a click in the plot': lambda: page.plot.picked.emit((20., 0.)), 'Show bounces': page.bounce_row.wanted.click, 'a number of bounces': page.advanced.changed.emit, 'Solve': page.solve_button.click}
    for first, second in (('blocks.exo', 'box.stl'), ('box.stl', 'blocks.exo')):
        for name, act in acts.items():
            page.bounce_row.wanted.setChecked(True); browse(page, work / first); coat(page, work / 'foam.csv'); looks(page, '3', f'0:350:{len(rows(page)) + 2}', '0')
            browse(page, work / second, wait=False); end = time.monotonic() + 20
            while page._survey.blocks is None and time.monotonic() < end:
                time.sleep(.001)                        # the window does nothing meanwhile, so it cannot look
            count = len(page.runs.runs); act(); at_once, raised[:] = list(raised), []
            pause(1); read(page)
            lines, shown = list(page.materials.lines()), [group for group in page.canvas.model.group_ids if not group.startswith('rays')]
            fits = lines == list(page._survey.blocks if len(page._survey.blocks) > 1 else ['']) and not raised
            say(not at_once and fits, f"{first} -> {second}, {name}: {', '.join(at_once + raised) or 'nothing raised'}; a second later the lines {lines}, the view {shown}"
                + (f"; {error(page) or str(len(page.runs.runs) - count) + ' new run'}" if name == 'Solve' else ''))
            done(page)
    sys.excepthook = before

if 'dropped' in parts:
    page = fresh('body.stl', '3', '0:350:10', '0')
    page.solve_button.click(); done(page)
    result = Path(page.runs.runs[0].path)
    from window import noise
    noise('n')[0].save(str(work / 'other.grim')); (work / 'words.docx').write_text('words')
    page = fresh()
    targets = {'the entries': page._entries, 'a field': page.output.edit, 'the shape': page.canvas, 'the list': page.runs, 'the tab': page}
    for name, target in targets.items():
        page.mesh.set_path(''); taken = drop(target, work / 'box.stl'); read(page)
        say(same(page.mesh.path(), work / 'box.stl') and page._survey.blocks is not None, f'a mesh on {name}: {Path(page.mesh.path()).name or "nothing"}, taken by {type(taken).__name__}')
    drop(page.canvas, result); say([run.name for run in page.runs.runs] == [result.stem] and page.runs.runs[0].plotted, f'a result: {rows(page)}')
    drop(page.canvas, result); say(len(page.runs.runs) == 1, f'the same once more: {len(page.runs.runs)} run in the list')
    count = window.table.rowCount(); taken = drop(page.canvas, work / 'other.grim'); settle(window, .5)
    say(window.table.rowCount() == count + 1 and len(page.runs.runs) == 1, f'a response of another kind: taken by {type(taken).__name__}, {window.table.rowCount() - count} new dataset in Plotting')
    window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .1)
    taken = drop(page.canvas, work / 'words.docx'); say(same(page.mesh.path(), work / 'box.stl'), f'a text: taken by {type(taken).__name__ if taken else "nobody"}, nothing changes')
    page.mesh.set_path(''); drop(page.canvas, work / 'words.docx', result, work / 'body.stl', work / 'other.grim'); read(page); settle(window, .3)
    say(same(page.mesh.path(), work / 'body.stl'), f'all of them together: the mesh {Path(page.mesh.path()).name}, {len(page.runs.runs)} run, {window.table.rowCount()} datasets')
    drop(page.canvas, work / 'missing.stl'); read(page)
    say('no such file' in page.mesh_hint.text(), f'a mesh that is gone: {page.mesh_hint.text()!r}')

if 'once' in parts:
    slashes = lambda path: str(path).replace(os.sep, '/')               # as Qt's file dialogs and drops write it
    page = fresh('body.stl', '2, 3', '0:355:5', '0')
    page.solve_button.click(); done(page)
    file = page.runs.runs[0].path
    open_results(page, slashes(file)); say(len(page.runs.runs) == 1, f'a result solved here, then opened in the dialog: {len(page.runs.runs)} run in the list')
    drop(page.canvas, file); say(len(page.runs.runs) == 1, f'then dropped: {len(page.runs.runs)} run in the list')
    mark(page, page.runs.runs[-1]); page.runs.use_button.click(); read(page)
    browse(page, slashes(work / 'body.stl')); drop(page.canvas, work / 'body.stl'); read(page)
    offered = [page.mesh.choice.itemText(row) for row in range(page.mesh.choice.count())]
    say(offered == ['body.stl'], f'the mesh of an opened result, chosen in the dialog and dropped: the list offers {offered}')
    page.output.edit.setText(Path(file).stem); page.output.edit.textEdited.emit(Path(file).stem)
    looks(page, '2, 3', '0:350:10', '0'); page.solve_button.click(); done(page)
    alike = [run for run in page.runs.runs if os.path.normcase(os.path.abspath(run.path)) == os.path.normcase(os.path.abspath(file))]
    say(len(alike) == 1 and len(alike[0].samples['azimuths']) == 36, f'solved again under the same name, 36 looks: the list has {[len(run.samples["azimuths"]) for run in alike]} looks for that file')
    for run in page.runs.runs:
        set_box(page, run)
    page.plotting_button.click(); pause(20, lambda: not window._po_handover._timer.isActive() and not window._background_job_active()); settle(window, .3)
    open_results(page, slashes(file)); window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .1)
    page.plotting_button.click(); pause(20, lambda: not window._po_handover._timer.isActive() and not window._background_job_active()); settle(window, .3)
    say(window.table.rowCount() == 1, f'shown in Plotting, opened again and shown once more: {window.table.rowCount()} dataset')

if window is not None:
    window.po_solver.request_cancel(); pause(20, lambda: not window.po_solver.job_is_running())
print('ALL RIGHT' if not wrong else f'{wrong} WRONG', flush=True)
os._exit(bool(wrong))
