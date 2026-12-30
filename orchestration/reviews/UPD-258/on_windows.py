"""on_windows.py CHECKOUT [library|whole|coated|stop|tab ...]: the PO Solver's compiled phase sums (UPD-258) on this computer.

library: which compiled libraries load; the sums against NumPy; whole random bodies with and without the library.
whole:   the example rocket with 360 looks and 1, 41 and 201 frequencies, as a run writes it to a file, with the library and with a Python that can't load it: seconds, how far the levels lie apart, and what the run says.
coated:  the same with the example's magnetic coating on the whole rocket.
stop:    a long run is stopped after a few seconds. How long does it take until it ends?
tab:     the PO Solver tab with the same rocket: the time it tells before the run, and the time the run takes.
Without a part: all of them. Works on Linux too."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
paths = [str(tree), str(tree / 'tools' / 'GHOST')]
sys.path[:0] = paths
LEFT_OUT = '''import ctypes
_load = ctypes.CDLL.__init__


def _without_phase(self, name, *rest, **more):
    if name and "ghost_phase" in str(name):
        raise OSError("left out for this check")
    _load(self, name, *rest, **more)


ctypes.CDLL.__init__ = _without_phase
'''


def python(*arguments, library=True, folder=None, limit=1200):
    """Another Python with these arguments: (seconds, what it wrote). Without the library no process of it can load it."""
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8')
    if not library:
        block = Path(folder) / 'left_out'
        block.mkdir(exist_ok=True)
        (block / 'sitecustomize.py').write_text(LEFT_OUT)
        paths_now = [str(block)]
    else:
        paths_now = []
    environment['PYTHONPATH'] = os.pathsep.join(paths_now + paths)
    begun = time.perf_counter()
    done = subprocess.run([sys.executable, *map(str, arguments)], env=environment, capture_output=True, text=True,
                          encoding='utf-8', errors='replace', timeout=limit, cwd=folder)
    return time.perf_counter() - begun, (done.stdout + done.stderr).strip(), done.returncode


def frequencies(count):
    import numpy as np
    return [10.] if count == 1 else np.linspace(2., 10., count).tolist()


def one_run(count, out, coated=False):
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    layer = str(tree / 'GRIM_Backend/po/example/magnetic_100mil.csv')
    begun = time.perf_counter()
    estimate_body_from_mesh(tree / 'GRIM_Backend/po/example/rocket.exo', units='inches', output_grim=out, frequencies_ghz=frequencies(count),
                            azimuths_deg=range(360), elevations_deg=[0.], **(dict(block_coatings=dict(nose=layer, body=layer, fins=layer)) if coated else {}))
    print(f'{time.perf_counter() - begun:.2f}')


def library(folder):
    seconds, said, code = python(tree / 'tools/GHOST/scripts/check_speed_paths.py', folder=folder)
    print('  ' + said.replace('\n', '\n  '))
    seconds, said, code = python(tree / 'tools/GHOST/scripts/check_speed_paths.py', library=False, folder=folder)
    print('  and with the library left out: ' + ' '.join(next((line for line in said.splitlines() if 'Phase' in line), 'no line about it').split()))
    for what in ('sums 11 30', 'bodies 11 90'):
        seconds, said, code = python('-W', 'ignore', here / 'library_same.py', tree, *what.split(), folder=folder)
        print(f'  library_same.py {what}: ' + ' | '.join(said.splitlines()[-3:]), f'(exit code {code})', flush=True)


def coated(folder):
    whole(folder, 'coated')


def whole(folder, *more):
    import numpy as np
    from GRIM_Backend.datasets.grid import RcsGrid
    for count in (1, 41, 201):
        took, levels = {}, {}
        for with_it in (True, False, True, False) if count < 200 else (True, False):
            out = Path(folder) / f'rocket_{count}_{with_it}.grim'
            out.unlink(missing_ok=True)
            seconds, said, code = python('-W', 'ignore', __file__, tree, 'one', count, out, *more, library=with_it, folder=folder)
            lines = said.splitlines()
            if code or len(lines) != 1:
                print(f'  WRONG: {count} frequencies, library {with_it}: exit code {code}, it says: {said[-1500:]}')
                break
            took.setdefault(with_it, []).append(float(lines[0]))
            grid = RcsGrid.load(str(out))
            levels[with_it] = np.asarray(grid.rcs)
        else:
            a, b = levels[True], levels[False]
            db = lambda f: 20 * np.log10(np.maximum(abs(f), 1e-30))
            some = db(b) > db(b).max() - 100
            print(f'  example rocket{", coated" if more else ""}, 360 looks, {count:3d} frequencies: {min(took[False]):6.1f} s without the library, {min(took[True]):6.1f} s with it '
                  f'({min(took[False]) / min(took[True]):.2f} times faster); levels at most {abs(db(a) - db(b))[some].max():.1e} dB apart, down to 100 dB below the peak; no message', flush=True)


def one_stop(after):
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    begun = time.perf_counter()
    out = Path('stopped.grim')
    try:
        estimate_body_from_mesh(tree / 'GRIM_Backend/po/example/rocket.exo', units='inches', output_grim=out, frequencies_ghz=frequencies(401),
                                azimuths_deg=[i / 5 for i in range(1800)], elevations_deg=[0., 5.], cancel_check=lambda: time.perf_counter() - begun > after)
        print('WRONG: it was not stopped')
    except BaseException as error:
        print(f'stopped after {after:g} s: ended {time.perf_counter() - begun - after:.2f} s later with {type(error).__name__}: {error}; a file is left: {out.exists()}')


def stop(folder):
    for after in (3, 12):
        seconds, said, code = python('-W', 'ignore', __file__, tree, 'one_stop', after, folder=folder)
        print(f'  {said[-600:]} (the program ended after {seconds:.1f} s, exit code {code})', flush=True)


def one_tab():
    import shutil
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from GRIM_Backend.po.tab import PoSolverTab
    tab = PoSolverTab()
    tab.ensure_loaded()
    tab.resize(1300, 850)
    tab.show()
    page = tab.workspace

    def until(done, limit=900.):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            time.sleep(.01)
            if time.perf_counter() - begun > limit:
                raise SystemExit('WRONG: waited too long')

    mesh = Path('rocket.exo').resolve()
    shutil.copy(tree / 'GRIM_Backend/po/example/rocket.exo', mesh)
    page.mesh._choose(str(mesh))
    page._choose_units('inches')
    until(lambda: page._survey is not None and not page._reading() and not page._look.isActive())
    until(lambda: not page._survey.running() and len(page._survey.speeds) == 4)
    for count in (1, 41, 201):
        for entry, text in zip(page.axes.values(), ('10' if count == 1 else f'2:10:{8 / (count - 1):g}', '0:359:1', '0')):
            if ':' in text:
                entry.set_range(*map(float, text.split(':')))
            else:
                entry.list.setText(text)
                entry.mode.setCurrentIndex(0)
        until(lambda: not page._look.isActive())
        page._tell_the_looks()
        told, exact = page.run_time.text(), page._survey.speeds[(False, False)].seconds(360, count)
        begun = time.perf_counter()
        page.solve_button.click()
        until(lambda: not page.job_is_running())
        seconds = time.perf_counter() - begun
        error = page.error.text() if page.error.isVisible() else 'none'
        print(f'{count:3d} frequencies: the tab says "{told}" ({exact:.1f} s), the run took {seconds:.1f} s; error: {error}; state: {page.runs.runs[0].state if page.runs.runs else "no run"}', flush=True)
        until(lambda: not page._look.isActive())
    sys.stdout.flush()
    os._exit(0)


def tab(folder):
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen' if sys.platform != 'win32' else 'windows')
    for with_it in (True, False):
        seconds, said, code = python('-W', 'ignore', __file__, tree, 'one_tab', library=with_it, folder=folder)
        lines = [line for line in said.splitlines() if 'propagateSizeHints' not in line]
        print(f'  {"with" if with_it else "without"} the library: ' + '\n    '.join(lines[-8:]) + ('' if not code else f' (exit code {code})'), flush=True)


asked = sys.argv[2:]
if asked[:1] == ['one']:
    one_run(int(asked[1]), asked[2], 'coated' in asked)
elif asked[:1] == ['one_stop']:
    one_stop(float(asked[1]))
elif asked[:1] == ['one_tab']:
    one_tab()
elif __name__ == '__main__':
    print(f'Python {sys.version.split()[0]}, {sys.platform}, {os.cpu_count()} processors')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
        work = str(Path(work).resolve())
        for part in asked or ('library', 'whole', 'stop', 'tab'):
            print(part + ':', flush=True)
            globals()[part](work)
