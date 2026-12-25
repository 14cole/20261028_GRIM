"""The PO Solver tab in the whole GRIM window: does everything fit at every size, and does the window go on answering?

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-063/tab_window.py [FOLDER FOR PICTURES]

At six window sizes and in seven states (empty, a mesh, blocks, a coated area, an error, a run, a result) it looks for widgets that lie over each
other, texts that are cut off, and a page that can't be scrolled to its end. Then how long the window stands still while a mesh of 330,000 triangles
is read, shown and solved, while a result is opened, and while another tab is used during a run. Last, GRIM is closed in every state. Two minutes.
"""
import io
import sys
import threading
import time
from contextlib import redirect_stderr
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtCore import QPoint, QRect, Qt, QTimer
from PySide6.QtWidgets import (QApplication, QAbstractButton, QComboBox, QLabel, QLineEdit, QMessageBox, QProgressBar, QScrollArea, QTableWidget, QWidget)
from window import app, open_window, settle, work
from tests.test_assembly_features import box, write_stl
from tests.test_assembly_surface_files import write_exodus

pictures = Path(sys.argv[1]) if len(sys.argv) > 1 else None
wrong, stderr = [], io.StringIO()
SIZES = [(1920, 1010), (1550, 900), (1366, 700), (1280, 673), (1280, 600), (1550, 900)]
if QApplication.platformName() == 'windows':
    screen = QApplication.primaryScreen().availableGeometry()
    print(f'screen {screen.width()} x {screen.height()}, scale {QApplication.primaryScreen().devicePixelRatio()}, font {QApplication.font().family()} {QApplication.font().pointSize()}')
    SIZES = [size for size in SIZES if size[0] <= screen.width() and size[1] + 35 <= screen.height()] or [(1280, 600)]


def say(right, text):
    wrong.extend([] if right else [text])
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def pause(seconds, until=None):
    end = time.monotonic() + seconds
    while time.monotonic() < end and not (until and until()):
        app.processEvents(); time.sleep(.003)
    return until() if until else True


def ellipsoid(size, times):
    corner = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
    t = np.array([corner[list(f)] for f in ((0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5))])
    for _ in range(times):
        a, b, c = np.moveaxis(t, 1, 0); ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        t = np.concatenate([np.stack(x, 1) for x in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return t / np.linalg.norm(t, axis=2, keepdims=True) * size


def exodus(path, names):
    """A box whose six sides are blocks with these names."""
    p = [(x * 1., y * 3., z * .5) for z in (0, 1) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))]
    sides = ((4, 3, 2, 1), (5, 6, 7, 8), (1, 2, 6, 5), (2, 3, 7, 6), (3, 4, 8, 7), (4, 1, 5, 8))
    write_exodus(path, np.array(p), [(number, 'SHELL4', np.array([side]) - 1) for number, side in enumerate(sides, 1)], names=[name[:32] for name in names])


write_stl(work / 'box.stl', box((1., 3., .5)))
write_stl(work / 'front.stl', box((1., 3., .5))[np.isclose(box((1., 3., .5))[..., 1].min(axis=1), 1.5)])
write_stl(work / 'large.stl', ellipsoid([.5, 2., .4], 7))
write_stl(work / 'large2.stl', ellipsoid([.5, 2.2, .4], 7))
(work / 'ram.csv').write_text('frequency_hz,resistance_ohm,reactance_ohm\n1e9,100,140\n9e9,140,160\n')
long = 'a_very_long_name_of_a_coating_as_FREDDY_writes_it_for_a_stack_of_five_layers_on_metal.csv'
(work / long).write_text((work / 'ram.csv').read_text())
exodus(work / 'blocks.exo', ['nose', 'body', 'leading edges of the main wing, up', 'inlet', 'tail', 'base'])

window = open_window(*SIZES[0])
settle(window, .3)
before = window.minimumSizeHint()
window.main_tabs.setCurrentWidget(window.po_solver)
settle(window, .4)
page = window.po_solver.workspace
after = window.minimumSizeHint()
say(after.width() <= max(before.width(), 1280) and after.height() <= max(before.height(), 673), f'the window can be as small as {after.width()} x {after.height()} with the tab, {before.width()} x {before.height()} without')


def choose(picker, path):
    picker.set_path(str(path)); picker.editing_finished.emit()
    pause(40, lambda: not page._look.isActive())


def shown(widget):
    return widget.isVisible() and widget.width() > 0 and widget.height() > 0


def place(widget):
    return QRect(widget.mapTo(window, QPoint(0, 0)), widget.size())


def seen(widget):
    """The part of it that isn't behind the edge of a scroll area."""
    area, up = place(widget), widget.parentWidget()
    while up is not None and up is not window:
        area = area.intersected(place(up)); up = up.parentWidget()
    return area


def look(state, size):
    where = f'{state}, {size[0]} x {size[1]}'
    if (window.width(), window.height()) != size:
        wrong.append(f'{where}: the window is {window.width()} x {window.height()}')
    kinds = (QAbstractButton, QComboBox, QLabel, QLineEdit, QProgressBar, QTableWidget)
    widgets = [w for w in page.findChildren(QWidget) if isinstance(w, kinds) and shown(w) and not w.window() is not window and not isinstance(w.parentWidget(), (QComboBox, QTableWidget)) and not (w.parentWidget() and isinstance(w.parentWidget().parentWidget(), QTableWidget))]
    widgets.append(page.plot.canvas if shown(page.plot.canvas) else page.canvas)
    for i, a in enumerate(widgets):
        for b in widgets[:i]:
            if a.isAncestorOf(b) or b.isAncestorOf(a):
                continue
            both = seen(a).intersected(seen(b))
            if both.width() > 1 and both.height() > 1:
                wrong.append(f'{where}: {type(a).__name__} {getattr(a, "text", str)()[:30]!r} lies over {type(b).__name__} {getattr(b, "text", str)()[:30]!r}')
    for w in widgets:
        if isinstance(w, QLabel) and w.text() and w.wordWrap() and w.heightForWidth(w.width()) > w.height() + 1:
            wrong.append(f'{where}: a text is cut off, {w.height()} of {w.heightForWidth(w.width())} pixels: {w.text()[:50]!r}')
        elif isinstance(w, QLabel) and w.text() and not w.wordWrap() and w.sizeHint().width() > w.width() + 1:
            wrong.append(f'{where}: a label is cut off, {w.width()} of {w.sizeHint().width()} pixels: {w.text()[:50]!r}')
        elif isinstance(w, QAbstractButton) and w.text() and w.minimumSizeHint().width() > w.width() + 1:
            wrong.append(f'{where}: a button is cut off, {w.width()} of {w.minimumSizeHint().width()} pixels: {w.text()[:50]!r}')
        elif not isinstance(w, QLabel) and not place(window.centralWidget()).adjusted(-2, -2, 2, 2).contains(seen(w)) and seen(w).isValid():
            wrong.append(f'{where}: {type(w).__name__} reaches out of the window')
    for area in page.findChildren(QScrollArea):
        if shown(area) and area.widget().width() > area.viewport().width() + 1:
            wrong.append(f'{where}: the entries are wider than their place, {area.widget().width()} of {area.viewport().width()} pixels')
    chart = page.plot.canvas if shown(page.plot.canvas) else page.canvas
    if min(chart.width(), chart.height()) < 180:
        wrong.append(f'{where}: the view has only {chart.width()} x {chart.height()} pixels')


def all_sizes(state):
    known = len(wrong)
    for number, size in enumerate(SIZES):
        window.resize(*size)
        settle(window, .12)
        look(state, size)
        if pictures and size in ((1280, 673), (1920, 1010), (1280, 600)) and number < 5:
            pictures.mkdir(exist_ok=True)
            window.grab().save(str(pictures / f"{state.replace(' ', '_')}_{size[0]}x{size[1]}.png"))
    print(f"{'right' if len(wrong) == known else 'WRONG'} {state}: at {len(SIZES)} sizes" + ''.join(f'\n      {text}' for text in wrong[known:known + 6]), flush=True)


class Pulse:
    """The longest time for which the window did not answer."""

    def __enter__(self):
        self.longest, self.last, self.timer = 0., time.perf_counter(), QTimer()
        self.timer.timeout.connect(self.beat); self.timer.start(5)
        return self

    def beat(self):
        now = time.perf_counter()
        self.longest, self.last = max(self.longest, now - self.last), now

    def __exit__(self, *_):
        self.beat(); self.timer.stop()


answers = []
QMessageBox.question = staticmethod(lambda *a, **k: answers.append(a[2]) or QMessageBox.StandardButton.Yes)
QMessageBox.warning = staticmethod(lambda *a, **k: answers.append(a[2]) or QMessageBox.StandardButton.Ok)
with redirect_stderr(stderr):
    all_sizes('empty')
    choose(page.mesh, work / 'box.stl')
    page.units.setCurrentIndex(page.units.findData('meters'))
    page.axes['frequencies_ghz'].setText('3')
    pause(.4)
    all_sizes('a mesh')
    page.coating.set_path(str(work / long))
    choose(page.coated_area, work / 'front.stl')
    all_sizes('a coated area')
    page.solve_button.click()
    if not pause(3, page.job_is_running):
        say(False, f'the run does not start: {page.error.text()}')
    pause(60, lambda: not page.job_is_running())
    all_sizes('a result')
    choose(page.mesh, work / 'blocks.exo')
    page.blocks.use({'nose': str(work / long), 'inlet': str(work / 'ram.csv')})
    page._materials_changed()
    page.views.setCurrentIndex(0)
    pause(.3)
    all_sizes('blocks')
    page.axes['frequencies_ghz'].setText('3, 12')
    page.solve_button.click()
    pause(.3)
    say(page.error.isVisible(), f'a frequency beyond the coating: {page.error.text()}')
    all_sizes('an error')

    # Does the window go on answering?
    window.resize(1550, 900)
    page.axes['frequencies_ghz'].setText('3')
    page.axes['azimuths_deg'].setText('0:359:1')
    page.coating.set_path('')
    with Pulse() as pulse:
        page.mesh.set_path(str(work / 'large.stl')); page.mesh.editing_finished.emit()
        pause(60, lambda: page._survey is not None and page._survey.blocks is not None)
        read = pulse.longest
        pause(1.5)
    say(pulse.longest < .5, f'a mesh of {page._survey.count:,} triangles: the window stood still for at most {1e3 * read:.0f} ms while it was read, {1e3 * pulse.longest:.0f} ms with the first drawing')
    page.axes['azimuths_deg'].setText('0:359.9:0.1')
    with Pulse() as pulse:
        page.solve_button.click()
        started = pause(10, page.job_is_running)
        pause(7)
        said = page.progress.format()
    say(started and pulse.longest < .5, f'while it is solved: at most {1e3 * pulse.longest:.0f} ms ({said})')
    all_sizes('a run')
    with Pulse() as pulse:
        window.main_tabs.setCurrentIndex(0); pause(.8)
        window.main_tabs.setCurrentWidget(window.po_solver); pause(.8)
        window.main_tabs.setCurrentWidget(window.ghost_integration); pause(1.5)
    say(pulse.longest < 1., f'another tab meanwhile: at most {1e3 * pulse.longest:.0f} ms')
    with Pulse() as pulse:
        for name in ('Dark', 'Windows Classic'):
            for method in ('_set_application_palette', 'set_application_palette', '_apply_application_palette'):
                if hasattr(window, method) and name in getattr(__import__('GRIM_Backend.ui.palette', fromlist=['x']), 'APPLICATION_PALETTES'):
                    try:
                        getattr(window, method)(name)
                    except Exception as error:
                        print('      theme not changed here:', type(error).__name__, error)
                    break
        pause(.8)
    print(f'      two other themes meanwhile: at most {1e3 * pulse.longest:.0f} ms')
    closed = window.close()
    say(not closed and window.isVisible() and bool(answers) and 'told to stop' in answers[-1] and window.main_tabs.currentWidget() is window.po_solver, f'closing GRIM during the run: {answers[-1] if answers else "no word"}')
    begun = time.monotonic()
    pause(60, lambda: not page.job_is_running())
    say(time.monotonic() - begun < 5 and not (work / 'large_po.grim').exists(), f'the run stopped {time.monotonic() - begun:.1f} s later, and left no file')
    say(not list(work.glob('.*tmp*')), 'and no half-written file')
    # Closed while the trial looks run.
    page.mesh.set_path(str(work / 'large2.stl')); page.mesh.editing_finished.emit()
    pause(60, lambda: page._survey.blocks is not None)
    survey = page._survey
    running, begun = survey.running(), time.monotonic()
    say(window.close(), f'GRIM closes while the trial looks {"run" if running else "have ended"}')
    while survey.running() and time.monotonic() - begun < 60:
        time.sleep(.02)
    print(f'      they ended {time.monotonic() - begun:.1f} s after that; threads left: {[t.name for t in threading.enumerate() if t is not threading.main_thread()]}')
noise = [line for line in stderr.getvalue().splitlines() if line.strip() and 'propagateSizeHints' not in line and 'findfont' not in line]
say(not noise, 'nothing on the error output' if not noise else 'on the error output: ' + ' | '.join(noise[-6:])[:900])
print('ALL RIGHT' if not wrong else f'{len(wrong)} WRONG')
