"""Every plot of both tabs in windows of many sizes: is it whole, readable and reachable, also after the window was made smaller and larger?

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-062/any_size.py [FOLDER FOR PICTURES]

For every plot, with the plot slider open and closed, the window goes through all sizes without a new plot. Looked at: controls that lie over the
plot, labels outside the picture, numbers that run into each other, two y labels that do, scroll bars where there is room enough, and whether the
window keeps its size. Then the mouse wheel over a plot that is scrolled, and how long drawing takes. Two minutes.
"""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication, QWidget
from window import RcsGrid, UNITS, add, choose_rows, open_window, settle

pictures = Path(sys.argv[1]) if len(sys.argv) > 1 else None
SIZES = [(1920, 1010), (1550, 900), (1366, 700), (1280, 673), (1280, 600), (1550, 900)]
if QApplication.platformName() == 'windows':                      # a real window can't be larger than the screen
    screen = QApplication.primaryScreen().availableGeometry()
    print(f'screen {screen.width()} x {screen.height()}, scale {QApplication.primaryScreen().devicePixelRatio()}, font {QApplication.font().family()} {QApplication.font().pointSize()}')
    SIZES = [size for size in SIZES if size[0] <= screen.width() and size[1] + 35 <= screen.height()] or [(1280, 600)]
window, wrong, seen, widest = open_window(*SIZES[0]), {}, 0, {}
az, fr = np.arange(-30., 31.), np.linspace(8, 12, 31)
for name, seed in (('one', 1), ('two', 2)):
    shape = (len(az), 3, len(fr), 1)
    rng = np.random.default_rng(seed)
    grid = RcsGrid(az, [0., 5., 10.], fr, ['VV'], units=UNITS, rcs=3e2 * (rng.normal(size=shape) + 1j * rng.normal(size=shape)))
    add(window, grid, name)
window.analysis_controls._sector_boxes = [{'name': 'left', 'azimuth_band': (-20., 0.), 'frequency_band': (8e9, 12e9)}]


def fault(what, where):
    wrong.setdefault(what, []).append(where)


def look(where, size):
    global seen
    seen += 1
    needs = window.minimumSizeHint().width()
    if needs > max(widest.values(), default=0):
        widest[where] = needs
    canvas = window.plot_canvas
    canvas.draw()
    figure, renderer, frame = window.plot_figure, canvas.get_renderer(), canvas.parentWidget()
    if (window.width(), window.height()) != (max(size[0], needs), size[1]):
        fault('the window has another size', f'{where}: {window.width()} x {window.height()}')
    place = lambda widget: (lambda corner: (corner.x(), corner.y(), corner.x() + widget.width(), corner.y() + widget.height()))(widget.mapTo(window, QPoint(0, 0)))
    x0, y0, x1, y1 = place(canvas)
    for widget in frame.findChildren(QWidget, options=Qt.FindDirectChildrenOnly) + [window.hover_readout]:
        if widget is canvas or not widget.isVisible() or widget.isWindow():
            continue
        a0, b0, a1, b1 = place(widget)
        if min(a1, x1) - max(a0, x0) > 0 and min(b1, y1) - max(b0, y0) > 0:
            fault('a control lies over the plot', f'{where}: {type(widget).__name__} {widget.objectName()}')
    view = window._plot_views.get(window._active_plot_tab) if hasattr(window, '_plot_views') else None
    if hasattr(view, 'verticalScrollBar'):
        if view.horizontalScrollBar().maximum():
            fault('it has to be scrolled sideways', where)
        if size[1] >= 900 and view.verticalScrollBar().maximum():
            fault('a scroll bar although the window is high', where)
    whole, labels, ylabels = figure.bbox, [], []
    for axes in figure.axes:
        for label in (axes.xaxis.label, axes.yaxis.label, axes.title):
            if axes.get_visible() and label.get_text().strip() and label.get_visible():
                box = label.get_window_extent(renderer)
                labels.append(box)
                if label is axes.yaxis.label:
                    ylabels.append(box)
                if min(box.x0, box.y0, whole.x1 - box.x1, whole.y1 - box.y1) < -1:
                    fault('a label reaches out of the picture', f'{where}: {label.get_text()!r} by {-min(box.x0, box.y0, whole.x1 - box.x1, whole.y1 - box.y1):.0f}')
        if axes.name != 'polar' and axes.get_visible():
            for axis, low, high in ((axes.yaxis, axes.bbox.y0, axes.bbox.y1), (axes.xaxis, axes.bbox.x0, axes.bbox.x1)):
                if not axis.get_visible():
                    continue
                across = axis is axes.xaxis
                boxes = [t.get_window_extent(renderer) for t in axis.get_ticklabels() if t.get_text() and t.get_visible()]
                spans = sorted((b.x0, b.x1) if across else (b.y0, b.y1) for b in boxes)
                spans = [s for s in spans if low - 1 <= sum(s) / 2 <= high + 1]
                if any(b[0] < a[1] - 1 for a, b in zip(spans, spans[1:])):
                    fault('numbers run into each other', f'{where}: {"x" if across else "y"} of axes {figure.axes.index(axes)}')
    if any(a.overlaps(b) for i, a in enumerate(ylabels) for b in ylabels[:i]):
        fault('two y labels run into each other', where)


started = time.time()
for tab, plots in (('plotting', (('azimuth_rect', 2), ('azimuth_polar', 2), ('frequency', 2), ('elevation_sweep', 2), ('waterfall', 1), ('waterfall', 2), ('compare', 2),
                                 ('delta_map', 2), ('sector_stats', 2), ('cdf', 2), ('range_freq', 1))),
                   ('isar', (('isar_image', 1), ('isar_composite', 1), ('az_vs_range', 1), ('isar_image', 2)))):
    window._show_plot_workspace(tab)
    window.plot_figure.set_dpi(100 * window.plot_canvas.device_pixel_ratio)
    slider = window._plot_controls_by_tab[tab]['slider']
    for name, rows in plots:
        choose_rows(window, *range(rows))
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()
        if name in ('azimuth_rect', 'azimuth_polar', 'elevation_sweep', 'cdf', 'compare'):
            window.list_freq.select_rows([0], clear=True)
        if name in ('waterfall', 'compare', 'delta_map', 'isar_image', 'isar_composite', 'az_vs_range', 'range_freq', 'sector_stats'):
            window.list_elev.select_rows([0], clear=True)
        for shown in (False, True):
            slider.setChecked(shown)
            window.resize(*SIZES[0])
            settle(window, .1)
            getattr(window, f'_plot_{name}')()
            settle(window, .25)
            if window.last_plot_mode != name:
                fault('no plot', f'{tab} {name} {window.last_plot_mode}')
                continue
            for number, size in enumerate(SIZES):
                window.resize(*size)
                settle(window, .15)
                look(f'{name} of {rows}{", slider open" if shown else ""}, {size[0]} x {size[1]}{" again" if number == 5 else ""}', size)
                if pictures and size in ((1280, 673), (1280, 600)):
                    pictures.mkdir(exist_ok=True)
                    window.grab().save(str(pictures / f'{tab}_{name}_{rows}_{"slider_" if shown else ""}{size[1]}.png'))
        slider.setChecked(False)
print('the window can be no narrower than ' + '; '.join(f'{n} ({w})' for w, n in list(widest.items())[-2:]))
print(f'{seen} looks at {window.width()} x {window.height()} and other sizes in {time.time() - started:.0f} s')

# The wheel over a plot that is scrolled halfway: zoom, not scrolling.
window._show_plot_workspace('plotting')
window._plot_controls_by_tab['plotting']['slider'].setChecked(True)
window.resize(1280, 600)
choose_rows(window, 0)
window._plot_waterfall()
settle(window, .5)
view = window._plot_views['plotting']
if hasattr(view, 'verticalScrollBar') and view.verticalScrollBar().maximum():
    bar, canvas, axes = view.verticalScrollBar(), window.plot_canvas, window.plot_ax
    bar.setValue(bar.maximum() // 2)
    settle(window, .2)
    before, at = (axes.get_xlim(), axes.get_ylim()), bar.value()
    x, y = axes.transAxes.transform((.5, .5)) / canvas.device_pixel_ratio
    spot = QPointF(x, canvas.height() - y)
    under = axes.transData.inverted().transform(axes.transAxes.transform((.5, .5)))
    QApplication.sendEvent(canvas, QWheelEvent(spot, canvas.mapToGlobal(spot.toPoint()).toPointF(), QPoint(), QPoint(0, 120), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
    settle(window, .3)
    canvas.draw()
    now = axes.transData.inverted().transform(axes.transAxes.transform((.5, .5)))
    if (axes.get_xlim(), axes.get_ylim()) == before:
        fault('the wheel over the plot does not zoom', 'waterfall, scrolled')
    if bar.value() != at:
        fault('the wheel over the plot scrolls', 'waterfall, scrolled')
    span = np.ptp(axes.get_xlim()), np.ptp(axes.get_ylim())
    if np.any(np.abs(now - under) > .02 * np.array(span)):
        fault('the zoom does not stay at the mouse', f'{under} becomes {now}')
    print('the wheel over a scrolled plot zooms at the mouse and does not scroll' if len(wrong) == 0 or not any('wheel' in w or 'zoom' in w for w in wrong) else 'look at the wheel')
else:
    print('nothing to scroll at 1280 x 600 with the slider open')
times = []
for _ in range(15):
    began = time.perf_counter(); window.plot_canvas.draw(); times.append(time.perf_counter() - began)
print(f'one drawing of a waterfall takes {1e3 * np.median(times):.0f} ms')
for what, places in wrong.items():
    print(f'WRONG {what}, {len(places)} times: ' + '; '.join(places[:6]))
print('ALL RIGHT' if not wrong else f'{sum(map(len, wrong.values()))} WRONG')
