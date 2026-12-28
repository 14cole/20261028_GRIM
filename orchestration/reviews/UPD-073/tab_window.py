"""The PO Solver tab with its list of runs in the whole GRIM window: does everything fit at every size, and does the window go on answering?

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-073/tab_window.py [sizes,answers [FOLDER FOR PICTURES]]

sizes:   at six window sizes, the smallest one, and in ten states it looks for widgets that lie over each other, texts that are cut off, a list of runs too low for one run,
         and texts of the plot and of the ring that reach out of their picture.
answers: how long the window stands still while a mesh of 330,000 triangles is read, shown and solved, with runs that wait, while the pointer moves over
         the plot of five runs with 3,601 looks each, while another tab is used, and when another theme is chosen.
"""
import io
import os
import sys
import threading
import time
from contextlib import redirect_stderr
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from matplotlib.backend_bases import MouseEvent
from PySide6.QtCore import QPoint, QRect, QTimer
from PySide6.QtWidgets import QAbstractButton, QApplication, QComboBox, QLabel, QLineEdit, QMessageBox, QScrollArea, QTableWidget, QWidget
from hand import browse, coat, coat_part, enter, looks, mark, read, rows, set_box
from window import app, open_window, settle, work
from tests.test_assembly_features import box, write_stl
from tests.test_assembly_surface_files import write_exodus

parts = sys.argv[1].split(',') if len(sys.argv) > 1 else ['sizes', 'answers']
pictures = Path(sys.argv[2]) if len(sys.argv) > 2 else None
wrong, stderr = [], io.StringIO()
SIZES = [(1920, 1010), (1550, 900), (1366, 700), (1280, 673), (1280, 650), (1550, 900)]
if QApplication.platformName() == 'windows':
    screen = QApplication.primaryScreen().availableGeometry()
    print(f'screen {screen.width()} x {screen.height()}, scale {QApplication.primaryScreen().devicePixelRatio()}, font {QApplication.font().family()} {QApplication.font().pointSize()}')
    SIZES = [size for size in SIZES if size[0] <= screen.width() and size[1] + 35 <= screen.height()] or [(1280, 650)]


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
write_stl(work / 'open.stl', box((1., 3., .5))[2:])
write_stl(work / 'front.stl', box((1., 3., .5))[np.isclose(box((1., 3., .5))[..., 1].min(axis=1), 1.5)])
(work / 'ram.csv').write_text('frequency_hz,resistance_ohm,reactance_ohm\n1e9,100,140\n9e9,140,160\n')
long = 'a_very_long_name_of_a_coating_as_FREDDY_writes_it_for_a_stack_of_five_layers_on_metal.csv'
(work / long).write_text((work / 'ram.csv').read_text())
exodus(work / 'blocks.exo', ['nose', 'body', 'leading edges of the main wing, up', 'inlet', 'tail', 'base'])
answers = []
QMessageBox.question = staticmethod(lambda *a, **k: answers.append(a[2]) or QMessageBox.StandardButton.Yes)
QMessageBox.warning = staticmethod(lambda *a, **k: answers.append(a[2]) or QMessageBox.StandardButton.Ok)

window = open_window(*SIZES[0])
settle(window, .3)
before = window.minimumSizeHint()
window.main_tabs.setCurrentWidget(window.po_solver)
settle(window, .4)
page = window.po_solver.workspace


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


def of_the_table(widget):
    return isinstance(widget, QTableWidget) or any(isinstance(up, (QComboBox, QTableWidget)) for up in (widget.parentWidget(), widget.parentWidget() and widget.parentWidget().parentWidget()))


def drawn_texts(chart):
    """(text, left, right, top, bottom) in pixels of the window, as Matplotlib really draws them."""
    renderer, found, ratio = chart.get_renderer(), [], chart.devicePixelRatioF()
    draw = renderer.draw_text

    def noted(gc, x, y, text, font, angle, ismath=False, mtext=None):
        wide, high, deep = renderer.get_text_width_height_descent(text, font, ismath)
        turned = np.isclose(angle % 180, 90)
        found.append((text, *(each / ratio for each in ((x - high, x + deep, y - wide, y) if turned else (x, x + wide, y - high + deep, y + deep)))))
        return draw(gc, x, y, text, font, angle, ismath=ismath, mtext=mtext)

    renderer.draw_text = noted
    try:
        chart.draw()
    finally:
        del renderer.draw_text
    return found


def look(where, size, spare=1):
    """In the smallest window the entries' scroll bar may hide a few pixels, ``spare``, of what stands at the edge."""
    if (window.width(), window.height()) != size:
        wrong.append(f'{where}: the window is {window.width()} x {window.height()}')
    widgets = [w for w in page.findChildren(QWidget) if isinstance(w, (QAbstractButton, QComboBox, QLabel, QLineEdit, QTableWidget)) and shown(w) and w.window() is window and (isinstance(w, QTableWidget) or not of_the_table(w))]
    charts = [chart for chart in (page.canvas, page.plot.canvas) if shown(chart)]
    for i, a in enumerate(widgets + charts):
        for b in (widgets + charts)[:i]:
            both = seen(a).intersected(seen(b))
            if not a.isAncestorOf(b) and not b.isAncestorOf(a) and both.width() > 1 and both.height() > 1:
                wrong.append(f'{where}: {type(a).__name__} {getattr(a, "text", str)()[:30]!r} lies over {type(b).__name__} {getattr(b, "text", str)()[:30]!r}, {both.width()} x {both.height()} pixels')
    for w in widgets:
        if isinstance(w, QLabel) and w.text() and w.wordWrap() and w.heightForWidth(w.width()) > w.height() + 1 and w.toolTip() != w.text():
            wrong.append(f'{where}: a text is cut off, {w.height()} of {w.heightForWidth(w.width())} pixels: {w.text()[:50]!r}')
        elif isinstance(w, QLabel) and w.text() and not w.wordWrap() and w is not page.plot.readout and w.sizeHint().width() > w.width() + 1:
            wrong.append(f'{where}: a label is cut off, {w.width()} of {w.sizeHint().width()} pixels: {w.text()[:50]!r}')
        elif isinstance(w, QAbstractButton) and w.text() and w.minimumSizeHint().width() > w.width() + spare:
            wrong.append(f'{where}: a button is cut off, {w.width()} of {w.minimumSizeHint().width()} pixels: {w.text()[:50]!r}')
        elif not isinstance(w, QLabel) and seen(w).isValid() and not place(window.centralWidget()).adjusted(-2, -2, 2, 2).contains(seen(w)):
            wrong.append(f'{where}: {type(w).__name__} reaches out of the window')
    for area in page.findChildren(QScrollArea):
        if shown(area) and area.widget().width() > area.viewport().width() + 1 and spare == 1:
            wrong.append(f'{where}: the entries are wider than their place, {area.widget().width()} of {area.viewport().width()} pixels')
        if shown(area):
            for w in area.widget().findChildren(QWidget):
                right = w.mapTo(area.widget(), QPoint(w.width(), 0)).x() - area.horizontalScrollBar().value()
                if isinstance(w, (QAbstractButton, QComboBox, QLineEdit)) and shown(w) and not of_the_table(w) and right > area.viewport().width() + spare:
                    wrong.append(f'{where}: {type(w).__name__} {(w.currentText() if isinstance(w, QComboBox) else w.text())[:26]!r} of the entries is cut off on the right by {right - area.viewport().width()} pixels')
        if shown(area) and area.viewport().height() < 150:
            wrong.append(f'{where}: only {area.viewport().height()} pixels for the entries')
    table = page.runs.table
    if shown(table) and table.viewport().height() < table.rowHeight(0):
        wrong.append(f'{where}: the list of runs shows {table.viewport().height()} pixels, one run needs {table.rowHeight(0)}')
    for name, chart in (('the shape', page.canvas), ('the plot', page.plot.canvas)):
        if not shown(chart):
            continue
        whole = place(chart)
        if seen(chart).height() < whole.height() - spare or seen(chart).width() < whole.width() - spare:
            wrong.append(f'{where}: {name} is cut off, {seen(chart).width()} x {seen(chart).height()} of {whole.width()} x {whole.height()} pixels')
        for text, left, right, high, low in drawn_texts(chart):
            out = max(-left, right - whole.width(), -high, low - whole.height())
            if out > 1.5:
                wrong.append(f'{where}: {text[:26]!r} of {name} reaches {out:.0f} pixels out of the picture of {whole.width()} x {whole.height()}')


def all_sizes(state):
    known = len(wrong)
    for number, size in enumerate(SIZES):
        window.resize(*size)
        settle(window, .15)
        look(f'{state}, {size[0]} x {size[1]}', size)
        if pictures and number < 5:
            pictures.mkdir(exist_ok=True)
            window.grab().save(str(pictures / f"{state.replace(' ', '_')}_{size[0]}x{size[1]}.png"))
    window.resize(1, 1); settle(window, .15)                            # as small as it gets
    smallest = window.width(), window.height()
    look(f'{state}, smallest window {smallest[0]} x {smallest[1]}', smallest, spare=5)
    if pictures:
        window.grab().save(str(pictures / f"{state.replace(' ', '_')}_smallest.png"))
    print(f"{'right' if len(wrong) == known else 'WRONG'} {state}: at {len(SIZES)} sizes and the smallest, {smallest[0]} x {smallest[1]}" + ''.join(f'\n      {text}' for text in wrong[known:known + 8]), flush=True)


def error():
    return page.error.text() if page.error.isVisible() else ''


def solve(wait=True):
    page.solve_button.click()
    if error():
        print('     ', error())
    return pause(90, lambda: not page.job_is_running()) if wait else None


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


with redirect_stderr(stderr):
    if 'sizes' in parts:
        after = window.minimumSizeHint()
        say(after.width() <= max(before.width(), 1280) and after.height() <= max(before.height(), 673), f'the window can be as small as {after.width()} x {after.height()} with the tab, {before.width()} x {before.height()} without')
        all_sizes('empty')
        browse(page, work / 'box.stl'); page.units.setCurrentIndex(page.units.findData('meters')); looks(page, '3', '0:359:1', '0, 10')
        pause(.4); all_sizes('a mesh')
        coat_part(page, work / 'front.stl'); coat(page, work / long); read(page)
        all_sizes('a coated area')
        solve(); all_sizes('a result')
        page.bounce_row.wanted.setChecked(True); pause(3, lambda: 'Following' not in page.bounce_row.said.text())
        all_sizes('a result with bounces')
        page.whole_button.click()
        for number, coating in enumerate(('', work / 'ram.csv', '', work / 'ram.csv')):
            coat(page, coating); looks(page, '3', '0:359:1', f'0, 1{number}'); solve()
        all_sizes('five results with bounces')
        page.bounce_row.wanted.setChecked(False); page.advanced.button.setChecked(True); pause(.2)
        all_sizes('five results, Advanced open')
        browse(page, work / 'open.stl'); looks(page, '3, 12', '0:359:3', '0'); coat(page, '')
        page.advanced.button.setChecked(False); solve()
        all_sizes('a mesh with holes and its warnings')
        coat(page, work / long); solve(wait=False); pause(.2)
        say(bool(error()), f'a frequency beyond the coating: {error()}')
        all_sizes('an error')
        browse(page, work / 'blocks.exo'); looks(page, '3', '0:359:3', '0'); page.materials.use({'nose': str(work / long), 'inlet': str(work / 'ram.csv')}); page._materials_changed(); pause(.3)
        all_sizes('blocks')
    if 'answers' in parts:
        window.resize(1550, 900)
        write_stl(work / 'large.stl', ellipsoid([.5, 2., .4], 7))
        page.units.setCurrentIndex(page.units.findData('meters')); looks(page, '3', '0:360:0.1', '0')
        browse(page, work / 'box.stl')
        for number, coating in enumerate(('', work / 'ram.csv')):                                   # 3,601 looks each, five of them plotted
            coat(page, coating)
            for elevation in ('0', '0, 5', '0, 10')[:3 - number]:
                enter(page, 'elevations_deg', elevation); solve(wait=False)
        pause(120, lambda: not page.job_is_running())
        for run in page.runs.runs:                                                                 # a run that is done is plotted alone since UPD-100
            set_box(page, run)
        plotted = [run for run in page.runs.runs if run.plotted]
        with Pulse() as pulse:
            for x in np.linspace(5, 355, 120):
                axes = page.plot.figure.axes[0]
                at = axes.transData.transform((x, np.mean(axes.get_ylim())))
                page.plot.canvas.callbacks.process('motion_notify_event', MouseEvent('motion_notify_event', page.plot.canvas, *at)); app.processEvents()
        say(len(plotted) == 5 and pulse.longest < .15, f'the pointer over {len(plotted)} curves of {len(plotted[0].samples["azimuths"])} looks: at most {1e3 * pulse.longest:.0f} ms, {page.plot.readout.toolTip()[:90]}')
        coat(page, ''); enter(page, 'azimuths_deg', '0:359.9:0.1'); enter(page, 'elevations_deg', '0')
        with Pulse() as pulse:
            browse(page, work / 'large.stl', wait=False); pause(60, lambda: page._survey is not None and page._survey.blocks is not None)
            while_read = pulse.longest
            pause(1.5)
        say(pulse.longest < .5, f'a mesh of {page._survey.count:,} triangles: the window stood still for at most {1e3 * while_read:.0f} ms while it was read, {1e3 * pulse.longest:.0f} ms with the first drawing')
        with Pulse() as pulse:
            for frequency in ('3', '4', '5'):
                enter(page, 'frequencies_ghz', frequency); solve(wait=False); pause(.1)
            pause(7)
            told = [row[3] for row in rows(page)][-3:]
        say(page.job_is_running() and pulse.longest < .5, f'three runs, one solved and two waiting: at most {1e3 * pulse.longest:.0f} ms ({told})')
        with Pulse() as pulse:
            for run in page.runs.runs[:5]:
                set_box(page, run, not run.plotted); pause(.1)
        say(pulse.longest < .5, f'five ticks meanwhile: at most {1e3 * pulse.longest:.0f} ms')
        with Pulse() as pulse:
            window.main_tabs.setCurrentIndex(0); pause(.8)
            window.main_tabs.setCurrentWidget(window.po_solver); pause(.8)
            window.main_tabs.setCurrentWidget(window.ghost_integration); pause(1.5)
            window.main_tabs.setCurrentWidget(window.po_solver); pause(.8)
        say(pulse.longest < 1.5, f'other tabs meanwhile: at most {1e3 * pulse.longest:.0f} ms')
        for name in ('Windows Classic', 'Colorful', 'Dark'):
            with Pulse() as pulse:
                window._apply_application_palette(name); pause(.6)
            say(pulse.longest < 1.5, f'the theme {name} meanwhile: at most {1e3 * pulse.longest:.0f} ms')
        closed = window.close()
        say(not closed and window.isVisible() and bool(answers) and 'told to stop' in answers[-1], f'closing GRIM meanwhile: {answers[-1] if answers else "no word"}')
        begun = time.monotonic(); pause(60, lambda: not page.job_is_running())
        say(time.monotonic() - begun < 5 and not list(work.glob('large_po*')) and not list(work.glob('.*tmp*')), f'all three stopped {time.monotonic() - begun:.1f} s later, and left no file')
        say(window.close(), f'then GRIM closes; threads left: {[t.name for t in threading.enumerate() if t is not threading.main_thread()]}')
noise = [line for line in stderr.getvalue().splitlines() if line.strip() and 'propagateSizeHints' not in line and 'findfont' not in line]
say(not noise, 'nothing on the error output' if not noise else 'on the error output: ' + ' | '.join(noise[-6:])[:900])
print('ALL RIGHT' if not wrong else f'{len(wrong)} WRONG', flush=True)
os._exit(bool(wrong))
