"""My own small helpers: GRIM's window with the example vehicle in it."""
import os, sys, pathlib, shutil, time, json, hashlib, contextlib
ME = pathlib.Path.cwd()
(ME / 'tmp').mkdir(exist_ok=True)
os.environ['TMPDIR'] = str(ME / 'tmp')
import tempfile
tempfile.tempdir = None
os.environ.setdefault('AT_MOST', '105')
from probe_kit import Probe, leave
import numpy as np

p = Probe(pathlib.Path(sys.argv[0]).stem)
D = p.work
tree = p.tree
EX = tree / 'GRIM_Backend/assembly/example'
POEX = tree / 'GRIM_Backend/po/example'
window = p.window()
from PySide6.QtCore import Qt, QPoint, QEvent, QPointF
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox, QLineEdit, QCheckBox, QPushButton, QLabel, QWidget
asked, answers = [], []


def _answer(kind):
    def ask(parent=None, title='', text='', *rest, **more):
        chosen = answers.pop(0) if answers else 'Yes'
        asked.append((kind, title, text, chosen))
        return getattr(QMessageBox.StandardButton, chosen)
    return staticmethod(ask)


QMessageBox.question, QMessageBox.warning = _answer('question'), _answer('warning')


def assembly():
    global panel, space
    window.main_tabs.setCurrentWidget(window._assembly_placeholder or window._assembly_workspace)
    p.pump()
    panel, space = window.feature_assembly_panel, window._assembly_workspace
    p.pump()
    return panel, space


def settle(seconds=100):
    """Until no job runs and nothing is waiting."""
    p.pump()
    end = time.time() + seconds
    quiet = 0
    while quiet < 4:
        busy = panel.job_is_running() or panel._geometry_preview_pending or panel._waiting_files if hasattr(panel, '_waiting_files') else panel.job_is_running() or panel._geometry_preview_pending
        quiet = 0 if busy else quiet + 1
        QApplication.processEvents(); time.sleep(.01)
        if time.time() > end:
            raise TimeoutError('panel is busy: ' + str((panel.job_is_running(), panel._geometry_preview_pending)))
    p.pump()


def example(folder='ex', names=('rocket.stl', 'rocket.grim', 'fastener.grim', 'fastener.csv', 'seam.grim', 'seam.csv')):
    place = D / folder
    place.mkdir(parents=True, exist_ok=True)
    for name in names:
        shutil.copy(EX / name, place / name)
    return place


def adds(**wanted):
    """Answer the windows that ask for a part: press Add, after changing what is wanted."""
    def go(dialog):
        dialog.accept()
        if dialog.problem.isVisibleTo(dialog):
            print('    dialog problem:', dialog.problem.text())
        return dialog.result()
    p.on_dialog['SolidDialog'] = p.on_dialog['LineDialog'] = go


adds()


def use(files, part=None):
    panel.use_files([str(f) for f in files], part)
    settle()


def inches():
    for box in (panel.surface_units, panel.coordinate_units):
        box.setCurrentIndex(box.findData('inches'))
    settle()


def vehicle(folder='ex'):
    place = example(folder)
    panel.clear_all(); settle()
    use([place / n for n in ('rocket.stl', 'rocket.grim', 'fastener.grim', 'fastener.csv', 'seam.grim', 'seam.csv')])
    inches()
    return place


def parts():
    return [(part.key, part.label if hasattr(part, 'label') else part.name, part.used, str(part.problem or '')) for part in panel.vehicle_parts()]


def told():
    return dict(title=panel.vehicle_title.text(), bar=panel.next_step_label.text(), below=panel.status_label.text(),
                output=panel.output_picker.path().replace(str(D), 'D'), find=not panel.find_files_button.isHidden(), build=panel.build_button.isEnabled())


def build(*given):
    answers[:] = given; asked.clear()
    if not panel.build_button.isEnabled():
        return False
    panel.build_button.click(); settle()
    return True


def menu(action, *files, given=()):
    asked.clear(); answers[:] = given
    p.files.extend(str(each) if each else '' for each in files)
    action.trigger(); settle()
    p.files.clear()


def rcs(path):
    from GRIM_Backend.datasets.grid import RcsGrid
    grid = RcsGrid.load(str(path))
    return np.asarray(grid.rcs)


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()[:12]


def files(place):
    return sorted(str(f.relative_to(place)) for f in pathlib.Path(place).rglob('*') if f.is_file() and f.suffix != '.lock')


def check_part(name, on):
    row = next(row for row, part in enumerate(panel.vehicle_parts()) if part.name == name)
    panel.parts_table.item(row, 0).setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
    settle()


def differ(a, b):
    """The largest difference of two fields in dB re the largest, and max |dB| difference of levels."""
    if a.shape != b.shape:
        return f'shapes {a.shape} {b.shape}'
    a, b = np.asarray(a), np.asarray(b)
    big = np.nanmax(np.abs(b))
    return dict(rel=float(np.nanmax(np.abs(a - b)) / big),
                dB=float(np.nanmax(np.abs(20 * np.log10(np.maximum(np.abs(a), 1e-12) / np.maximum(np.abs(b), 1e-12))))))


def done(code=0):
    if p.problems:
        for each in p.problems:
            print('  PROBLEM', each['where'], each['error']); print(each.get('trace', '')[-1500:])
    if p.dialogs:
        print('  dialogs:', p.dialogs)
    sys.stdout.flush()
    os.chdir(ME)
    if not os.environ.get('KEEP'):
        shutil.rmtree(D, ignore_errors=True)
    leave(code)


def clear():
    """Rerun-safe: forget what was asked."""
    asked.clear(); answers.clear(); p.dialogs.clear()


def off(a, b, down=40):
    """Share of the samples within ``down`` dB of the peak of b where a is more than 3 dB off, and the largest difference there."""
    la, lb = (20 * np.log10(np.maximum(np.abs(x), 1e-30)) for x in (a, b)); strong = lb > lb.max() - down
    d = np.abs(la - lb)[strong]
    return f'{100 * np.mean(d > 3):.1f} % of the samples within {down} dB of the peak are more than 3 dB off, at most {d.max():.1f} dB'


_probe_hook = sys.excepthook


def _tell(kind, value, tb):          # an error of my own script is not to end it silently
    import traceback
    print('   UNCAUGHT', ''.join(traceback.format_exception(kind, value, tb))[-900:])
    _probe_hook(kind, value, tb)


sys.excepthook = _tell
