"""What an independent review found in the PO Solver tab, one case after the other. Each line says what somebody would see.

    tab_faults.py CHECKOUT [replace,levels,blocks,twice,early,end,open,small]

replace: a file that exists is replaced without a question after the save window was canceled, or got a name without its ending.
levels:  files that Plotting made from a result, opened in the tab, against GRIM's own reading of them.
blocks:  the mesh is exported again, with one block or with other shares, while the tab is open.
twice:   the same skin in two blocks whose nodes were not merged.
early:   Solve pressed while the mesh is still read: can one see and cancel it, does it take what was entered then, and may GRIM be closed?
end:     a folder that can't be written, and a file that can't be replaced: when is it said, and is the finished result kept?
open:    Open result… for coatings in other folders, and for two coating files of the same name.
small:   files that are no results, and a body without its mesh handed to the Assembly tab.
About a minute.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_LOGGING_RULES', 'default.warning=false')
root = Path(sys.argv[1]).resolve()
parts = sys.argv[2].split(',') if len(sys.argv) > 2 else ['replace', 'levels', 'blocks', 'twice', 'early', 'end', 'open', 'small']
sys.path[:0] = [str(root), str(root / 'tools/GHOST'), str(Path(__file__).resolve().parent)]
import numpy as np
from PySide6.QtCore import QEventLoop, QSettings, QTimer
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from GRIM_Backend.datasets import transforms
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.po import workspace as po
from by_hand import coat, looks
from tests.test_assembly_features import box, load, write_stl
from tests.test_assembly_surface_files import CORNERS, QUADS, write_exodus

app = QApplication.instance() or QApplication([])
RAM, FOAM = ('frequency_hz,resistance_ohm,reactance_ohm\n2e9,%s\n6e9,%s\n' % (z, z) for z in ('100,140', '377,0'))
YES, NO, NODES = QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No, (CORNERS - .5) * [.4, 1., .2]
folder, wrong, exports = Path(tempfile.mkdtemp()), 0, []


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def until(done, limit=60.):
    end = time.monotonic() + limit
    while not done() and time.monotonic() < end:
        app.processEvents(); time.sleep(.004)
    return bool(done())


def fill(page, mesh, frequencies='3', azimuths='0:330:30', elevations='0'):
    page.units.setCurrentIndex(page.units.findData('meters'))
    page.mesh.set_path(str(mesh)); page.mesh.editing_finished.emit()
    looks(page, frequencies, azimuths, elevations)
    until(lambda: not page._look.isActive())


def new(mesh=None, **entries):
    page = po.PoSolverWorkspace(); page.resize(1300, 800); page.show(); app.processEvents()
    if mesh:
        fill(page, mesh, **entries)
    return page


def solve(page, answer=YES):
    """Press Solve, answer the question; how often it was asked."""
    with mock.patch.object(po.QMessageBox, 'question', return_value=answer) as asked:
        page.solve_button.click()
        until(lambda: getattr(page, '_waiting', None) is None and not page.job_is_running())
    until(lambda: not page._look.isActive())
    return asked.call_count


def exodus(path, *blocks, nodes=NODES):
    """blocks: a name and which sides of the box, 0 to 4 or 'top'."""
    top = [4, 5, 6, 7]
    write_exodus(path, nodes, [(n, 'SHELL4', np.array([top if side == 'top' else list(QUADS[side]) for side in sides])) for n, (_name, sides) in enumerate(blocks, 1)], [name for name, _sides in blocks])
    exports.append(path)
    os.utime(path, ns=(len(exports) * 10**9,) * 2)                  # every export is a new one


error = lambda page: page.error.text() if page.error.isVisible() else ''
write_stl(folder / 'box.stl', box())
(folder / 'ram.csv').write_text(RAM); (folder / 'foam.csv').write_text(FOAM)

if 'replace' in parts:
    for what, chosen, target in (('canceled', '', 'box_po.grim'), ('given the name box_po', 'box_po', 'box_po.grim'), ('given the name run_3.5GHz', 'run_3.5GHz', 'run_3.5GHz.grim')):
        page = new(folder / 'box.stl')
        (folder / target).write_bytes(b'precious other data')
        with mock.patch.object(QFileDialog, 'getSaveFileName', return_value=(str(folder / chosen) if chosen else '', '')):
            page.output.button.click()
        asked = solve(page, NO)
        kept = (folder / target).read_bytes()[:8] == b'precious'
        say(asked and kept, f"save window {what}, then Solve: {target} exists, {'asked first' if asked else 'not asked'}, {'kept' if kept else 'REPLACED'}")
        (folder / target).unlink(); page.close()

if 'levels' in parts:
    page = new(folder / 'box.stl', frequencies='3, 6', azimuths='0:350:10')
    solve(page)
    grid, other = RcsGrid.load(page.result), RcsGrid.load(page.result)
    other.extra.pop('component_provenance_json')
    for name, make in {'as solved': lambda: grid, 'cropped': lambda: grid.axis_crop(azimuths=np.arange(0., 91., 10.)), 'offset by 10 dB': lambda: transforms.offset_db(grid, 10.), 'coherent sum': lambda: grid.coherent_add(other),
                       'regridded': lambda: transforms.regrid_axis(grid, 'azimuth', values=np.arange(0., 340., 5.)), 'other phase center': lambda: transforms.translate_phase_center(grid, x_m=.1, y_m=0., z_m=0.),
                       'incoherent sum': lambda: grid.incoherent_add(other), 'VV alone': lambda: grid.axis_crop(polarizations=['VV'])}.items():
        file, made = folder / 'made.grim', make()
        made = made[0] if isinstance(made, tuple) else made
        made.save(str(file))
        page.error.hide(); page.result_title.setText('')
        try:
            page.open_result(str(file))
        except Exception as problem:
            say(False, f'levels, {name}: {type(problem).__name__}: {problem}, and the tab says nothing')
            continue
        back = RcsGrid.load(str(file))
        if error(page) and not page.result_title.text():
            say(True, f'levels, {name}: not taken: {error(page)}')
            continue
        names = list(map(str, back.polarizations))
        shown = getattr(page.plot, '_names', ['VV', 'HH'])
        channel = [names.index(pol) for pol in shown]
        with np.errstate(divide='ignore', invalid='ignore'):
            gap = np.nanmax(np.abs(page.plot._levels - 10 * np.log10(np.asarray(back.rcs_power, float)[..., channel])))
        say(gap < 1e-3 and set(shown) == {'VV', 'HH'} & set(names), f'levels, {name}: {" and ".join(shown)} shown {gap:.2f} dB beside those of the file')
    page.close()

if 'blocks' in parts:
    for left_over in (False, True):
        page = new(folder / 'box.stl')
        if left_over:
            coat(page, folder / 'foam.csv')
        exodus(folder / 'a.exo', ('hull', [0, 2, 4, 1]), ('nose', ['top', 3]))
        fill(page, folder / 'a.exo'); coat(page, folder / 'ram.csv', 1)
        exodus(folder / 'a.exo', ('body', [0, 2, 4, 1, 'top', 3]))
        solve(page)
        title = page.result_title.text() if page.result else ''
        say(bool(error(page)) and not title, f"nose coated, exported again with one block{', a coating left from an earlier mesh' if left_over else ''}: {'solved without a word: ' + title[title.find(':') + 2:] if title else error(page)}")
        page.close(); (folder / 'a_po.grim').unlink(missing_ok=True)
    exodus(folder / 'a.exo', ('hull', [0, 2, 4, 1]), ('nose', ['top', 3]))
    page = new(folder / 'a.exo')
    exodus(folder / 'a.exo', ('hull', [0]), ('nose', ['top', 3, 1, 2, 4]))
    page._look_at_files(); until(lambda: not page._look.isActive())
    shown, true = [page.materials._names[name].toolTip() for name in ('hull', 'nose')], [f'{100 * share:.3g}%' for share in page._survey.blocks.values()]
    say(all(share in text for share, text in zip(true, shown)), f'exported again with the same names and other shares: the lines say {shown}, the mesh has {true}')
    page.close()

if 'twice' in parts:
    top, levels = [4, 5, 6, 7], {}
    for order in (('hull', 'roof', 'patch'), ('hull', 'patch', 'roof')):
        cells = {'hull': QUADS, 'roof': [top], 'patch': [[n + 8 for n in top]]}
        write_exodus(folder / 'twice.exo', np.concatenate([NODES, NODES]), [(n, 'SHELL4', np.array(cells[name])) for n, name in enumerate(order, 1)], list(order))
        page = new(folder / 'twice.exo', elevations='0, 90')
        coat(page, folder / 'foam.csv', order.index('patch')) if page._has_blocks() else None
        solve(page)
        said = ' '.join((error(page), page.mesh_hint.text(), page.result_checks.text()))
        if page.result:
            levels[order[1]] = (10 * np.log10(load(page.result)['rcs_power'][0, 1, 0, 0]), json.loads(str(load(page.result)['component_provenance_json']))['coated_share'], 'patch' in said)
        else:
            levels[order[1]] = said.strip()[:200]
        page.close(); (folder / 'twice_po.grim').unlink(missing_ok=True)
    good = all(isinstance(each, str) or each[2] for each in levels.values())
    say(good, 'the top in two blocks, metal and coated, with nodes of their own: ' + '; '.join(each if isinstance(each, str) else f'{first} listed first gives {each[0]:.1f} dBsm from above and {100 * each[1]:.0f} % coated' for first, each in levels.items()))

if 'early' in parts:
    big = box()
    for _ in range(7):
        a, b, c = np.moveaxis(big, 1, 0); ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        big = np.concatenate([np.stack(x, 1) for x in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    write_stl(folder / 'big.stl', big)
    page = new(); started = []
    page.units.setCurrentIndex(page.units.findData('meters')); looks(page, '3', '0:330:30', '0')
    begin = page._start
    page._start = lambda settings: (started.append(settings['frequencies_ghz']), begin(settings))
    page.mesh.set_path(str(folder / 'big.stl')); page.mesh.editing_finished.emit()
    page.solve_button.click(); app.processEvents()
    if started or not page._survey.running():
        print('      the mesh was read before Solve could be pressed')
    else:
        say(page.cancel_button.isVisible(), f"Solve pressed while {len(big):,} triangles are read: Cancel is {'shown' if page.cancel_button.isVisible() else 'not shown'}, Solve {'stays as it was' if page.solve_button.isVisible() and page.solve_button.isEnabled() else 'is out of reach'}, "
            f"the entries {'can still be changed' if page.axes['frequencies_ghz'].isEnabled() else 'are locked'}")
        if page.axes['frequencies_ghz'].isEnabled():
            looks(page, '1')
        until(lambda: started or error(page))
        say(started in ([], [(3.,)]), f"it was pressed with 3 GHz, and {'started with ' + str(started[0][0]) + ' GHz' if started else 'did not start: ' + error(page)}")
        page.request_cancel(); until(lambda: not page.job_is_running())
    page.close()
    code = '''
import os, sys
sys.argv[1:], __file__ = [ROOT, 'none'], FILE
exec(open(FILE, encoding='utf-8').read().split("if 'replace' in parts")[0])
from GRIM_Backend.ui.app import GrimCutWindow
w = GrimCutWindow(settings=QSettings(str(folder / 'grim.ini'), QSettings.IniFormat)); w.show(); app.processEvents()
w._add_dataset_row(RcsGrid(np.arange(0., 10.), [0.], [3.], ['VV'], rcs=np.ones((10, 1, 1, 1), complex), units=dict(azimuth='deg', elevation='deg', frequency='GHz')), 'derived', 'made here'); w.table.setCurrentCell(0, 0)
w.main_tabs.setCurrentWidget(w.po_solver); app.processEvents(); page = w.po_solver.workspace
page.units.setCurrentIndex(page.units.findData('meters')); looks(page, '3', '0:359:0.1', '0')
def warning(*a, **k):
    loop = QEventLoop(); QTimer.singleShot(4000, loop.quit); loop.exec()        # a person reads the question
    return QMessageBox.StandardButton.Discard
QMessageBox.warning = staticmethod(warning)
page.mesh.set_path(BIG); page.mesh.editing_finished.emit()
QTimer.singleShot(0, lambda: (page.solve_button.click(), w.close()))
QTimer.singleShot(40000, app.quit)
code = app.exec(); print('run on:', page.job_is_running(), flush=True); sys.exit(code)
'''.replace('ROOT', repr(str(root))).replace('FILE', repr(str(Path(__file__).resolve()))).replace('BIG', repr(str(folder / 'big.stl')))
    run = subprocess.run([sys.executable, '-W', 'ignore', '-c', code], capture_output=True, text=True)
    say(run.returncode == 0, f"Solve pressed while the mesh is read, then GRIM closed, whose question about unsaved datasets stands for 4 s: GRIM ended with {run.returncode}, {' '.join(line for line in (run.stdout + run.stderr).splitlines() if 'propagate' not in line and 'findfont' not in line)[:150]}")

if 'end' in parts:
    for what, output in (('a folder that cannot be written', Path('/sys/box_po.grim')), ('a file that cannot be replaced', folder / 'taken.grim')):
        if output.parent != folder and os.name == 'nt':
            continue
        page, seen, held = new(folder / 'box.stl', azimuths='0:359:1', elevations='0:80:10'), [], None
        if output.parent == folder and os.name == 'nt':
            output.write_bytes(b'open elsewhere'); held = open(output, 'rb')
        elif output.parent == folder:
            output.mkdir()
        begin = page._start
        page._start = lambda settings: (begin(settings), page._worker.progress.connect(lambda percent, _text: seen.append(percent)))
        page.output.set_path(str(output)); before = set(folder.iterdir()); solve(page)
        left = [file.name for file in set(folder.iterdir()) - before]
        early = max(seen, default=0) < 50
        say(early or (output.parent == folder and left), f"{what}: said after {max(seen, default=0)} % of the run: {error(page)[:120]!r}; the finished result {'is kept as ' + left[0] if left else 'is not needed' if early else 'is lost'}")
        held and held.close(); page.close()

if 'open' in parts:
    for name in ('mesh', 'm1', 'm2', 'm3'):
        (folder / name).mkdir()
    exodus(folder / 'mesh/b.exo', ('hull', [0, 2, 4, 1]), ('nose', ['top', 3]))
    (folder / 'm1/ram.csv').write_text(RAM); (folder / 'm2/foam.csv').write_text(FOAM); (folder / 'm3/ram.csv').write_text(FOAM)
    for files in ((folder / 'm1/ram.csv', folder / 'm2/foam.csv'), (folder / 'm1/ram.csv', folder / 'm3/ram.csv')):
        page = new(folder / 'mesh/b.exo')
        for row, file in enumerate(files):
            coat(page, file, row)
        known = list(page.materials.materials().values())
        solve(page); page.open_result(page.result); until(lambda: not page._look.isActive())
        now = list(page.materials.materials().values())
        short = lambda some: [str(file).replace(str(folder), '').lstrip('/\\') for file in some]
        say(now == known, f'solved with {short(known)}, then the same result opened again in the same tab: {short(now)} {error(page)}')
        page.close(); (folder / 'mesh/b_po.grim').unlink()

if 'small' in parts:
    page = new(folder / 'box.stl')
    solve(page)
    data = Path(page.result).read_bytes(); rng, odd = np.random.default_rng(1), {}
    for n in range(400):
        damaged = bytearray(data[:rng.integers(0, len(data))] if n % 4 == 0 else data)
        if n % 4:
            at = rng.integers(0, len(damaged)); size = len(damaged[at:at + rng.integers(1, 300)])
            damaged[at:at + size] = rng.integers(0, 256, size=size, dtype=np.uint8).tobytes()
        (folder / 'damaged.grim').write_bytes(b'' if n == 0 else bytes(damaged))
        try:
            po.result_record(folder / 'damaged.grim')
        except ValueError:
            pass
        except Exception as problem:
            odd[type(problem).__name__] = odd.get(type(problem).__name__, 0) + 1
    say(not odd, f'400 damaged results: {odd or "all explained"}')
    from GRIM_Backend.ui.app import GrimCutWindow
    window = GrimCutWindow(settings=QSettings(str(folder / 'grim.ini'), QSettings.IniFormat)); window.show()
    panel, tab = window.feature_assembly_panel, window.po_solver
    for name in ('warning', 'question', 'information', 'critical'):
        setattr(QMessageBox, name, staticmethod(lambda *a, **k: YES))
    write_stl(folder / 'gone.stl', 2 * box())
    for mesh in ('box.stl', 'gone.stl'):
        window.main_tabs.setCurrentWidget(tab); app.processEvents(); page = tab.workspace
        fill(page, folder / mesh); solve(page)
        if mesh == 'gone.stl':
            (folder / mesh).unlink(); page.open_result(page.result); until(lambda: not page._look.isActive())
        page.assembly_button.click(); until(lambda: not panel.job_is_running() and not panel._geometry_preview_timer.isActive(), 20)
    say(Path(panel.surface_picker.path()).name != 'box.stl', f"the body {Path(panel.base_picker.path()).name} handed to the Assembly tab without its mesh: Assembly now has the mesh {Path(panel.surface_picker.path()).name or 'none'}")
print('ALL RIGHT' if not wrong else f'{wrong} WRONG', flush=True)
os._exit(bool(wrong))
