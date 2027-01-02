"""Use the whole application at random and report every error that reaches the user or the console.

    python random_use.py CHECKOUT OUT [SEED] [SECONDS] [TAB]

Buttons, lists, combo boxes, number fields, menus, plots and dialogs of every tab, with small real files. The window also changes its size
and goes from one simulated monitor to another with a different scaling. Errors
are grouped by the line of GRIM that raised them, each with the last actions before it. An error that appears
here need not come from a submitted update, so run the same on main as well. Not part of run.py, because two runs
never do the same: jobs end at different moments. With TAB, such as "PO Solver" or "Full Wave", it stays on this tab.

GRIM runs in a process of its own. If that ends with a crash, the last actions are printed. COLLECT_IN_THREAD=SECONDS in the environment lets only a
background thread collect Python's garbage, that often: what the collector must not free outside the main thread then shows much sooner.
"""
import collections
import fnmatch
import importlib
import json
import os
import random
import re
import subprocess
import sys
import time
import traceback

if __name__ == '__main__' and not os.environ.get('RANDOM_USE_INSIDE') and len(sys.argv) > 2:
    os.makedirs(sys.argv[2], exist_ok=True)
    actions = os.path.join(os.path.abspath(sys.argv[2]), f"random_{sys.argv[3] if len(sys.argv) > 3 else 1}_actions.txt")
    longest = 2 * float(sys.argv[4] if len(sys.argv) > 4 else 60) + 150             # its own limit is a minute shorter, and does not end every process on Windows
    try:
        ended = subprocess.run([*os.environ.get('UNDER', '').split('|')[:-1], sys.executable, *(f'-W{option}' for option in sys.warnoptions), *sys.argv], env=dict(os.environ, RANDOM_USE_INSIDE=actions), timeout=longest).returncode
    except subprocess.TimeoutExpired:
        ended = 0xDEAD
    if ended not in (0, 1) and os.path.exists(actions):
        with open(actions, encoding='utf-8', errors='replace') as said:
            lines = said.read().splitlines()
        print(f'\n{"STUCK" if ended == 0xDEAD else f"CRASHED with {ended & 0xFFFFFFFF:#x}"} after {len(lines)} actions. The last ones:\n   ' + '\n   '.join(lines[-25:]), flush=True)
    sys.exit(ended if ended in (0, 1) else 3)

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('MPLBACKEND', 'Agg')
import numpy as np
from matplotlib.cbook import CallbackRegistry
from probe_kit import Probe, leave, point_targets

seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1
seconds = float(sys.argv[4]) if len(sys.argv) > 4 else 60.
only = sys.argv[5] if len(sys.argv) > 5 else ''
rng = random.Random(seed)
p = Probe(f'random_{seed}', paths=('tools/GHOST',), limit=seconds * 2 + 90)
if os.environ['QT_QPA_PLATFORM'] == 'offscreen':        # three monitors of different scaling, as Windows reports them; the working folder is p.work now
    monitors = [dict(name=f'{percent} percent', x=2000 * k, y=0, width=1900, height=1100, logicalDpi=.96 * percent, logicalBaseDpi=96, dpr=1) for k, percent in enumerate((100, 150, 200))]
    (p.work / 'monitors.json').write_text(json.dumps(dict(synchronousWindowSystemEvents=True, screens=monitors)))
    os.environ['QT_QPA_PLATFORM'] = 'offscreen:configfile=monitors.json'
w = p.window()

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtTest import QTest
from shiboken6 import isValid
from GRIM_Backend.datasets.grid import RcsGrid

if only.startswith(('PO', 'Full')):     # what a person does there, from the reviews of the PO Solver tab
    sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'reviews', 'UPD-073'))
    import hand

UNITS = dict(azimuth='deg', elevation='deg', frequency='GHz')
NEVER = ('quit', 'exit', 'close grim')
app = p.app()
recent, found, done, began = collections.deque(maxlen=8), {}, collections.Counter(), time.monotonic()
written = open(os.environ.get('RANDOM_USE_INSIDE') or os.devnull, 'w', encoding='utf-8', errors='replace', buffering=1)
if os.environ.get('COLLECT_IN_THREAD'):
    import gc
    import threading

    def collect():
        while True:
            time.sleep(float(os.environ['COLLECT_IN_THREAD']))
            gc.collect()
    gc.disable()
    threading.Thread(target=collect, daemon=True).start()


def watch():
    """After a minute without a new action: what was done last, where GRIM is, and whether it draws again and again."""
    told, before = 0, 0
    while told < 5:
        time.sleep(5)
        still = time.monotonic() - moved[0]
        if still < 60 + 20 * told:
            told = 0 if still < 60 else told
            before = drawn[0]
            continue
        told += 1
        print(f'\nNOTHING NEW for {still:.0f} s, {drawn[0] - before} figures drawn since the last look. Before it: ' + ' > '.join(recent), flush=True)
        before = drawn[0]
        for frame, line in traceback.walk_stack(sys._current_frames()[threading.main_thread().ident]):
            place = frame.f_code.co_filename.replace('\\', '/')
            print(f'   {"/".join(place.split("/")[-3:])}:{line} {frame.f_code.co_name}', end='')
            shown = {k: v for k, v in list(frame.f_locals.items()) if isinstance(v, (bool, int, float, str, np.floating))} if 'GRIM_Backend' in place else {}
            print(f'   {str(shown)[:400]}' if shown else '', flush=True)
            if 'GRIM_Backend' in place and frame.f_code.co_name in ('execute', '_fit_legend'):
                axes = getattr(frame.f_locals.get('self'), 'axes' if frame.f_code.co_name == 'execute' else 'iq_axes', None)
                if axes is not None:
                    print(f'      {len(axes.lines)} lines with {sum(len(x.get_xdata()) for x in axes.lines)} samples, {len(axes.collections)} collections, {len(axes.patches)} patches, {len(axes.texts)} texts, '
                          f'canvas {axes.figure.bbox.width:.0f} by {axes.figure.bbox.height:.0f}, x {axes.get_xlim()}, y {axes.get_ylim()}', flush=True)


import threading
from matplotlib.figure import Figure
moved, drawn, draw_figure = [time.monotonic()], [0], Figure.draw


def draw_and_count(self, *more, **options):
    drawn[0] += 1
    return draw_figure(self, *more, **options)


Figure.draw = draw_and_count
threading.Thread(target=watch, daemon=True).start()


def files():
    """Small files of every kind the tabs can open."""
    made = []
    for name, az, f in (('sector', np.arange(-20, 20.5, 1.), np.linspace(8, 12, 17)), ('turn', np.arange(0, 361., 5.), np.linspace(8, 12, 9)),
                        ('other band', np.arange(-20, 20.5, 1.), np.linspace(13, 15, 9)), ('one look', np.array([0.]), np.array([10.]))):
        el = np.array([0., 5.])
        grid = RcsGrid(az, el, f, ['VV', 'HH'], rcs=point_targets(az, el, f), units=UNITS)
        grid.save(str(p.work / f'{name}.grim'))
        made.append(p.work / f'{name}.grim')
    grid = RcsGrid(az := np.arange(0, 360, 10.), [0.], [9., 10.], ['VV'], rcs_power=np.ones((len(az), 1, 2, 1)), units=UNITS)
    grid.save(str(p.work / 'power only.grim'))
    (p.work / 'broken.grim').write_bytes(b'not a dataset')
    (p.work / 'table.csv').write_text('frequency_ghz,er_real,er_imag,mu_real,mu_imag\n8,4,-0.1,1,0\n12,4,-0.2,1,0\n', encoding='utf-8')
    (p.work / 'points.csv').write_text('name,x,y,z\nA,0.1,0,0\nB,0,0.1,0\n', encoding='utf-8')
    return made + [p.work / name for name in ('power only.grim', 'broken.grim', 'table.csv', 'points.csv')] + meshes()


def meshes():
    """Bodies, a part of one, one with blocks, one with holes, and coatings for them."""
    where = 'GRIM_Backend.tests' if (p.tree / 'GRIM_Backend/tests/test_assembly_surface_files.py').is_file() else 'tests'      # before UPD-122
    shared, exodus = (importlib.import_module(f'{where}.{name}') for name in ('test_assembly_features', 'test_assembly_surface_files'))
    box, write_stl, CORNERS, QUADS, write_exodus = shared.box, shared.write_stl, exodus.CORNERS, exodus.QUADS, exodus.write_exodus
    body = box((.4, 1., .2))
    for name, t in (('box.stl', body), ('long box.stl', box((.2, 2., .2))), ('front.stl', body[np.isclose(body[..., 1].min(axis=1), .5)]), ('open.stl', body[2:])):
        write_stl(p.work / name, t)
    write_exodus(p.work / 'blocks.exo', (CORNERS - .5) * [.4, 1., .2], [(1, 'SHELL4', np.array([list(QUADS[side]) for side in (0, 2, 4, 1)])), (2, 'SHELL4', np.array([[4, 5, 6, 7], list(QUADS[3])]))], ['hull', 'nose'])
    (p.work / 'damaged.stl').write_text('solid nothing')
    for name, ohm in (('ram.csv', '100,140'), ('foam.csv', '377,0')):
        (p.work / name).write_text(f'frequency_hz,resistance_ohm,reactance_ohm\n1e9,{ohm}\n12e9,{ohm}\n')
    return [p.work / name for name in ('box.stl', 'long box.stl', 'front.stl', 'open.stl', 'blocks.exo', 'damaged.stl', 'ram.csv', 'foam.csv')]


def note(text):
    moved[0] = time.monotonic()
    recent.append(text)
    written.write(f'{time.monotonic() - began:7.2f} s  {text}'.replace('\n', ' ')[:200] + '\n')
    done[text.split(':')[0]] += 1


def caught(where, kind, value, tb):
    """Group by the deepest line that belongs to GRIM."""
    lines = [f for f in traceback.extract_tb(tb) if str(p.tree) in os.path.abspath(f.filename)]
    at = f'{os.path.relpath(lines[-1].filename, p.tree)}:{lines[-1].lineno} {lines[-1].name}' if lines else where
    entry = found.setdefault((at, kind.__name__), dict(count=0, text=p._mask(str(value))[:300], actions=list(recent),
                                                       trace=p._mask(''.join(traceback.format_exception(kind, value, tb)))[-2500:]))
    entry['count'] += 1


p._uncaught = caught
sys.excepthook = lambda *error: caught('uncaught', *error)


def process(registry, *args, _process=CallbackRegistry.process, **kwargs):
    # Matplotlib prints an error in a mouse or key handler and goes on, so it never reaches the hook above.
    registry.exception_handler = lambda error: caught('in a plot', type(error), error, error.__traceback__)
    _process(registry, *args, **kwargs)


CallbackRegistry.process = process

# --- dialogs and menus answered at random -------------------------------------------------------------------------
data = files()
fresh = iter(range(10 ** 6))
dialogs, asks = QtWidgets.QFileDialog, QtWidgets.QInputDialog


def fitting(kinds):
    """The files that a dialog with this filter shows, and now and then any other."""
    ends = re.findall(r'\*[^ ;)]*', str(kinds).split(';;')[0])
    there = [*data, *p.work.glob('*_po*.grim')]
    shown = [file for file in there if any(fnmatch.fnmatch(file.name.lower(), end.lower()) for end in ends)]
    return shown if shown and rng.random() < .85 else there


def existing(parent=None, caption='', start='', kinds='', *_, **__):
    return str(rng.choice(fitting(kinds))), ''


def several(parent=None, caption='', start='', kinds='', *_, **__):
    some = fitting(kinds)
    return [str(one) for one in rng.sample(some, min(len(some), rng.randint(1, 3)))], ''


def target(parent=None, caption='', start='', *rest, **named):
    if rng.random() < .2:
        return '', ''
    ending = os.path.splitext(str(start))[1] or rng.choice(['.grim', '.csv', '.png', '.json'])
    return str(p.work / f'saved {next(fresh)}{ending}'), ''


dialogs.getOpenFileName, dialogs.getOpenFileNames = staticmethod(existing), staticmethod(several)
dialogs.getSaveFileName = staticmethod(target)
dialogs.getExistingDirectory = staticmethod(lambda *_, **__: str(p.work) if rng.random() < .8 else '')
asks.getText = staticmethod(lambda *_, **__: (rng.choice(['A', 'new name', '', '3', 'ü λ']), rng.random() < .8))
asks.getInt = staticmethod(lambda *_, **__: (rng.randint(1, 5), rng.random() < .8))
asks.getDouble = staticmethod(lambda *_, **__: (rng.uniform(-5, 5), rng.random() < .8))
asks.getItem = staticmethod(lambda parent=None, title='', label='', items=(), *_, **__: (rng.choice(list(items) or ['']), rng.random() < .8))
QtWidgets.QColorDialog.getColor = staticmethod(lambda *_, **__: QtGui.QColor(rng.randint(0, 255), 90, 120) if rng.random() < .8 else QtGui.QColor())   # sometimes canceled
QtGui.QDesktopServices.openUrl = staticmethod(lambda *_: True)
boxes = QtWidgets.QMessageBox
boxes.question = staticmethod(lambda *_, **__: rng.choice([boxes.StandardButton.Yes, boxes.StandardButton.No]))
depth = 0


def run_dialog(dialog, *_):
    """A few actions inside, then accept or reject."""
    global depth
    if isinstance(dialog, boxes) or depth > 1:
        shown = dialog.buttons() if isinstance(dialog, boxes) else []
        if shown:
            chosen = rng.choice(shown)
            dialog.clickedButton = lambda: chosen
        return rng.choice([1, 0]) if not isinstance(dialog, boxes) else int(rng.choice([boxes.StandardButton.Yes, boxes.StandardButton.No]).value)
    note(f'dialog: {type(dialog).__name__} "{dialog.windowTitle()}"')
    depth += 1
    try:
        dialog.setModal(False)
        dialog.show()
        settle(3)
        for _ in range(rng.randint(0, 4)):
            act(dialog)
            if not dialog.isVisible():
                return QtWidgets.QDialog.result(dialog)      # some dialogs keep their answer in an attribute of that name
        (dialog.accept if rng.random() < .7 else dialog.reject)()
        settle(3)
        if dialog.isVisible():
            dialog.reject()
        return QtWidgets.QDialog.result(dialog)
    finally:
        depth -= 1


def answer_menu():
    """Choose from an open menu. PySide always runs Qt's own QMenu.exec, so a timer does it from inside."""
    menu = app.activePopupWidget()
    if not isinstance(menu, QtWidgets.QMenu):
        if menu is not None:
            menu.close()
        return
    actions = [a for a in menu.actions() if a.isEnabled() and a.isVisible() and not a.isSeparator() and a.text().replace('&', '').lower() not in NEVER]
    if not actions or rng.random() < .15:
        menu.close()
        return
    chosen = rng.choice(actions)
    note(f'menu: {chosen.text()}')
    if chosen.menu():
        menu.setActiveAction(chosen)       # opens the menu below it, which the next call answers
    else:
        QTest.mouseClick(menu, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.NoModifier, menu.actionGeometry(chosen).center())


QtWidgets.QDialog.exec = run_dialog
boxes.exec = run_dialog


# --- one random action --------------------------------------------------------------------------------------------
def settle(rounds=6):
    for _ in range(rounds):
        app.processEvents()
        time.sleep(.002)


def label(widget):
    text = getattr(widget, 'text', lambda: '')()
    return f'{type(widget).__name__} "{(text or widget.toolTip() or widget.objectName() or "").splitlines()[0][:50] if (text or widget.toolTip() or widget.objectName()) else ""}"'


window_of = QtWidgets.QWidget.window       # some dialogs have an attribute of that name


def usable(root, kind):
    return [x for x in root.findChildren(kind) if x.isVisibleTo(root) and x.isEnabled() and window_of(x) is window_of(root)]


def press(root):
    buttons = [b for b in usable(root, QtWidgets.QAbstractButton) if b.text().replace('&', '').strip().lower() not in NEVER]
    if buttons:
        one = rng.choice(buttons)
        note(f'button: {label(one)}')
        one.click()


def pick(root):
    boxes_ = [b for b in usable(root, QtWidgets.QComboBox) if b.count() > 1]
    if boxes_:
        one = rng.choice(boxes_)
        index = rng.randrange(one.count())
        note(f'combo box: {one.objectName() or type(one).__name__} to "{one.itemText(index)[:40]}"')
        one.setCurrentIndex(index)
        one.activated.emit(index)


def rows(root):
    views = [v for v in usable(root, QtWidgets.QAbstractItemView) if v.model() is not None and v.model().rowCount(v.rootIndex()) and not isinstance(v, QtWidgets.QHeaderView)]
    if not views:
        return
    view = rng.choice(views)
    index = view.model().index(rng.randrange(view.model().rowCount(view.rootIndex())), rng.randrange(1 if isinstance(view.model(), QtCore.QAbstractListModel) else max(1, view.model().columnCount(view.rootIndex()))))
    spot = view.visualRect(index).center()
    if not view.viewport().rect().contains(spot):
        view.scrollTo(index)
        spot = view.visualRect(index).center()
    kind = rng.choice(['click'] * 6 + ['double click', 'menu', 'empty space', 'all'])
    note(f'list: {kind} in {view.objectName() or type(view).__name__} row {index.row()}')
    keys = rng.choice([QtCore.Qt.KeyboardModifier.NoModifier] * 3 + [QtCore.Qt.KeyboardModifier.ControlModifier, QtCore.Qt.KeyboardModifier.ShiftModifier])
    if kind == 'all':
        view.selectAll()
    elif kind == 'empty space':
        QTest.mouseClick(view.viewport(), QtCore.Qt.MouseButton.LeftButton, keys, QtCore.QPoint(5, view.viewport().height() - 4))
    elif kind == 'menu':
        view.customContextMenuRequested.emit(spot)
    elif kind == 'double click':
        QTest.mouseDClick(view.viewport(), QtCore.Qt.MouseButton.LeftButton, keys, spot)
    else:
        QTest.mouseClick(view.viewport(), QtCore.Qt.MouseButton.LeftButton, keys, spot)


def number(root):
    spins = usable(root, (QtWidgets.QDoubleSpinBox)) + usable(root, QtWidgets.QSpinBox) + usable(root, QtWidgets.QSlider)
    if spins:
        one = rng.choice(spins)
        low, high = max(one.minimum(), -400), min(one.maximum(), 400)
        value = rng.uniform(low, high) if isinstance(one, QtWidgets.QDoubleSpinBox) else rng.randint(int(low), max(int(low), int(high)))
        note(f'number: {one.objectName() or type(one).__name__} to {value:.4g}')
        one.setValue(value)


def words(root):
    fields = [x for x in usable(root, QtWidgets.QLineEdit) if not x.isReadOnly() and not isinstance(x.parent(), QtWidgets.QAbstractSpinBox)]
    if fields:
        one = rng.choice(fields)
        text = rng.choice(['', '0', '10', '-10 to 10', '8, 10, 12', '1e9', 'abc', '350:10', 'VV', '0.5', str(rng.choice(data)), 'ü'])
        if only and rng.random() < .8:      # something that this tab can use
            text = rng.choice(['3', '2, 4', '9', '0, 90, 180', '0', '30', '5', '10', '-20, 0, 20', '180'])
        note(f'text: "{text}" in {one.objectName() or one.placeholderText()[:40] or type(one).__name__}')
        one.setText(text)
        one.textEdited.emit(text)
        one.editingFinished.emit()


def plot(root):
    canvases = [c for c in root.findChildren(QtWidgets.QWidget) if hasattr(c, 'mpl_connect') and c.isVisibleTo(root)]
    if canvases:
        one = rng.choice(canvases)
        place = lambda: QtCore.QPoint(rng.randrange(max(1, one.width())), rng.randrange(max(1, one.height())))
        start, stop = place(), place()
        button = rng.choice([QtCore.Qt.MouseButton.LeftButton] * 3 + [QtCore.Qt.MouseButton.RightButton])
        note(f'plot: drag with the {button.name[:-6].lower()} button')
        QTest.mousePress(one, button, QtCore.Qt.KeyboardModifier.NoModifier, start)
        QTest.mouseMove(one, stop)
        settle(2)
        QTest.mouseRelease(one, button, QtCore.Qt.KeyboardModifier.NoModifier, rng.choice([start, stop]))


def tab(root):
    bars = [t for t in usable(root, QtWidgets.QTabWidget) if t.count() > 1]
    if bars:
        one = rng.choice(bars)
        index = rng.choice([k for k in range(one.count()) if one.isTabVisible(k) and one.isTabEnabled(k)] or [one.currentIndex()])
        note(f'tab: {one.tabText(index)}')
        one.setCurrentIndex(index)


def drop(root):
    some = [str(x) for x in rng.sample(data, rng.randint(1, 3))]
    note(f'drop: {[os.path.basename(x) for x in some]}')
    if not only:
        w._handle_files_dropped(some)
        return
    page, urls = main_tabs.currentWidget(), QtCore.QMimeData()
    urls.setUrls([QtCore.QUrl.fromLocalFile(x) for x in some])
    copy, left, none = QtCore.Qt.DropAction.CopyAction, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.NoModifier
    target = rng.choice([page, *[x for x in usable(page, QtWidgets.QWidget) if x.acceptDrops()]])
    while target is not None:               # the first one that takes it, as for a real drop
        enter = QtGui.QDragEnterEvent(QtCore.QPoint(5, 5), copy, urls, left, none)
        app.sendEvent(target, enter)
        if target.acceptDrops() and enter.isAccepted():
            app.sendEvent(target, QtGui.QDropEvent(QtCore.QPointF(5, 5), copy, urls, left, none))
            return
        target = None if target.isWindow() else target.parentWidget()


def key(root):
    keys = rng.choice([QtCore.Qt.Key.Key_Delete, QtCore.Qt.Key.Key_Escape, QtCore.Qt.Key.Key_Right, QtCore.Qt.Key.Key_Return])
    note(f'key: {keys.name}')
    QTest.keyClick(app.focusWidget() or w, keys)


def monitor(root):
    """Drags the window to another monitor, whose scaling is another one."""
    others = [screen for screen in app.screens() if screen is not w.screen()]
    if others:
        one = rng.choice(others)
        note(f'monitor: {one.name()}')
        w.windowHandle().setScreen(one)
        w.move(one.geometry().topLeft() + QtCore.QPoint(20, 20))


def size(root):
    note(f'size: {(new := (rng.randint(700, 1800), rng.randint(450, 1000)))[0]} x {new[1]}')
    w.resize(*new)


def bar(root):
    """An entry of the menu bar, such as another theme."""
    entries, menus = [], [action.menu() for action in w.menuBar().actions() if action.menu()]
    while menus:
        for action in menus.pop().actions():
            if action.menu():
                menus.append(action.menu())
            elif action.isEnabled() and action.isVisible() and not action.isSeparator() and action.text().replace('&', '').strip().lower() not in NEVER:
                entries.append(action)
    if entries:
        one = rng.choice(entries)
        note(f'menu bar: {one.text()}')
        one.trigger()


def solver_pages():
    """The pages of PO Solver and, since UPD-284, Full Wave that have been opened."""
    return [tab.workspace for tab in getattr(w, 'solver_tabs', (w.po_solver,)) if tab.workspace is not None]


def solve(root):
    """Only on the PO Solver and Full Wave tabs: a mesh and looks that are right, then Solve. The random texts alone hardly ever lead to a run."""
    page = next((page for page in solver_pages() if page.isVisible()), None)
    if page is None:                            # "Show in Plotting" may have gone to another tab, where nobody can press Solve
        return
    mesh, full = rng.choice([x for x in data if x.name in ('box.stl', 'long box.stl', 'blocks.exo')]), page is not w.po_solver.workspace
    note(f'solve: {mesh.name}')
    for key, texts in (('frequencies_ghz', ('0.5', '0.3, 0.6') if full else ('3', '2, 4')), ('azimuths_deg', ('0:360:30', '0, 90, 180', '0:90:5')), ('elevations_deg', ('0', '-20, 0, 20'))):
        hand.enter(page, key, rng.choice(texts))
    hand.drop(page, mesh)
    for _ in range(rng.choice([1, 20, 60])):
        settle(1)
    if page.solve_button.isEnabled():
        QTest.mouseClick(page.solve_button, QtCore.Qt.MouseButton.LeftButton)


def act(root):
    for _ in range(100):                    # an open menu has the mouse and the keyboard: nobody can use anything else until it is answered
        if app.activePopupWidget() is None:
            break
        settle(1)
    window = root is w                      # the others only make sense for GRIM's own window
    rng.choices((press, pick, rows, number, words, plot, tab, drop, key, solve, monitor, size, bar), (
        30, 12, 26, 8, 8 if not only else 16, 10, 4 * (window and not only), 2 * window, 3, 12 * (window and only.startswith(('PO', 'Full'))), .7 * window, .7 * window, 2 * window))[0](root)


main_tabs = w.main_tabs
menus = QtCore.QTimer()
menus.timeout.connect(answer_menu)
menus.start(15)
end = time.time() + seconds
w._handle_files_dropped([str(x) for x in data[:4]])
steps = 0
while time.time() < end:
    if steps % 40 == 0:
        if steps % 400 == 0 and w.table.rowCount() < 3:
            w._handle_files_dropped([str(x) for x in data[:4]])
        main_tabs.setCurrentIndex(rng.randrange(main_tabs.count()) if not only else next(k for k in range(main_tabs.count()) if main_tabs.tabText(k).startswith(only)))
        note(f'tab: {main_tabs.tabText(main_tabs.currentIndex())}')
    try:
        for dialog in [x for x in app.topLevelWidgets() if isinstance(x, QtWidgets.QDialog) and x.isVisible()]:
            try:
                if isValid(dialog):
                    act(dialog)
            except RuntimeError:
                if isValid(dialog):
                    raise
                # GRIM closed the window itself meanwhile, such as the progress of a job that ended.
            if rng.random() < .2 and isValid(dialog):
                dialog.close()
        act(w)
    except Exception:
        caught('direct call', *sys.exc_info())
    settle(rng.choice([1, 3, 10]))
    steps += 1

print(f'{p.name}: {steps} actions{f" on the {only} tab" if only else ""} in {seconds:.0f} s, {len(found)} different errors, {len(p.warned)} kinds of warning')
print('   ' + ', '.join(f'{k} {n}' for k, n in done.most_common()))
if only.startswith(('PO', 'Full')):
    runs = [run for page in solver_pages() for run in page.runs.runs]
    print(f"   {len([*p.work.glob('*_po*.grim'), *p.work.glob('*_full_wave*.grim')])} results saved, in the list at the end: {dict(collections.Counter(run.state for run in runs))}")
    for said, n in collections.Counter(re.sub(r'\d+', 'N', run.said) for run in runs if run.state == 'Failed').items():
        print(f'   {n}x failed: {said[:200]}')
for (at, kind), entry in sorted(found.items(), key=lambda item: -item[1]['count']):
    print(f"\n{entry['count']}x {kind} at {at}\n   {entry['text']}\n   before it: " + ' > '.join(entry['actions']))
with open(p.out / f'{p.name}.txt', 'w', encoding='utf-8') as log:
    for (at, kind), entry in found.items():
        log.write(f"==== {entry['count']}x {kind} at {at}\n{entry['trace']}\nbefore it: {entry['actions']}\n\n")
    log.write('\n'.join(sorted(p.warned)))
sys.stdout.flush()
leave(1 if found else 0)
