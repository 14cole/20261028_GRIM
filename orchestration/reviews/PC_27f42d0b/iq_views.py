"""Can the I/Q views of Phase Analysis be read? For each view: the size of the plot, what the legend covers, and texts printed over each other.

    WORK=EMPTY_FOLDER PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python iq_views.py PICTURE_FOLDER [WIDTH HEIGHT]

The runs: a target of three scatterers, 8 to 12 GHz. "repeats" are measurements with noise of 1 percent, 0.1 dB and 2 degrees of drift.
"equal" are two runs that differ by 1e-5 only, as in the check on the PC.
"""
import sys
import time
from pathlib import Path

HERE, pictures = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
size = tuple(map(int, sys.argv[2:4])) or (1500, 900)
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parents[1] / 'checks')]
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from window import app, button, choose_rows, open_window, pick, settle, work
from probe_kit import leave
from PySide6.QtWidgets import QPushButton

pictures.mkdir(parents=True, exist_ok=True)
UNITS = {'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'ghz', 'rcs_linear_quantity': 'sigma_3d', 'rcs_log_unit': 'dBsm', 'phase': 'rad'}
chance = np.random.default_rng(7)
f = np.linspace(8., 12., 101)
k = 2 * np.pi * f / .299792458
target = 1. * np.exp(2j * k * .02) + .5 * np.exp(-2j * k * .11) + .25 * np.exp(2j * k * .21)


def save(name, field):
    RcsGrid([0.], [0.], f, ['HH'], rcs=field[None, None, :, None], units=UNITS).save(str(work / f'{name}.grim'))


for number in range(5):
    drift = 10 ** (chance.normal(0, .1) / 20) * np.exp(1j * np.radians(chance.normal(0, 2.)))
    save(f'repeat_{number + 1}', target * drift + .01 * (chance.normal(size=len(f)) + 1j * chance.normal(size=len(f))))
for number in range(2):
    save(f'equal_{number + 1}', target * (1. + 1e-5 * number * (1. + 1j)))

window = open_window(*size)
settle(window, .3)
window.main_tabs.setCurrentIndex(0)
window._handle_files_dropped([str(path) for path in sorted(work.glob('*.grim'))])
end = time.monotonic() + 30
while time.monotonic() < end and (window.table.rowCount() < 7 or window._background_job_active()):
    app.processEvents()
    time.sleep(.005)
names = [window.table.item(row, 0).text() for row in range(window.table.rowCount())]


def look(name):
    """What stands where on the canvas, in dots."""
    settle(window, .3)
    canvas = window.plot_canvas
    canvas.draw()
    figure = canvas.figure
    renderer = canvas.get_renderer()
    total = figure.bbox
    for ax in figure.axes:
        if not ax.get_visible() or not ax.get_xlabel().startswith('I'):
            continue
        box = ax.get_window_extent(renderer)
        said = [f'plot {box.width:.0f} x {box.height:.0f} of {total.width:.0f} x {total.height:.0f}']
        legend = ax.get_legend()
        if legend is not None and legend.get_visible():
            cover = legend.get_window_extent(renderer)
            across, up = (max(0., min(getattr(box, high), getattr(cover, high)) - max(getattr(box, low), getattr(cover, low))) for low, high in (('x0', 'x1'), ('y0', 'y1')))
            said.append(f'legend covers {across * up / box.width / box.height:.0%}')
            hidden = seen = 0
            for line in ax.get_lines():
                if not line.get_visible() or line.get_label().startswith('_child') and len(line.get_xdata()) > 3000:
                    continue
                x, y = np.asarray(line.get_xdata(), float), np.asarray(line.get_ydata(), float)
                if line.get_marker() in (None, 'None', '') and line.get_label().startswith('_') or not len(x):
                    continue
                at = ax.transData.transform(np.column_stack([x, y])[np.isfinite(x) & np.isfinite(y)])
                inside = (at[:, 0] >= cover.x0) & (at[:, 0] <= cover.x1) & (at[:, 1] >= cover.y0) & (at[:, 1] <= cover.y1)
                hidden += inside.sum(); seen += len(at)
            for points in ax.collections:
                at = ax.transData.transform(np.asarray(points.get_offsets(), float).reshape(-1, 2)) if hasattr(points, 'get_offsets') else np.zeros((0, 2))
                inside = (at[:, 0] >= cover.x0) & (at[:, 0] <= cover.x1) & (at[:, 1] >= cover.y0) & (at[:, 1] <= cover.y1)
                hidden += inside.sum(); seen += len(at)
            said.append(f'{hidden} of {seen} points under the legend')
            for what, text in (('the y label', ax.yaxis.label), ('the title', ax.title), ('the x label', ax.xaxis.label)):
                if text.get_text() and text.get_window_extent(renderer).overlaps(cover):
                    said.append(f'legend over {what}')
        for what, axis in (('x', ax.xaxis), ('y', ax.yaxis)):
            shift = axis.get_offset_text()
            if shift.get_text():
                said.append(f'offset {shift.get_text()!r} on {what}' + (' PRINTED OVER THE LABEL' if shift.get_window_extent(renderer).overlaps(axis.label.get_window_extent(renderer)) else ''))
        print(f'{name}: ' + ', '.join(said), flush=True)
    window.grab().save(str(pictures / f'{name.replace("/", "").replace(" ", "_")}.png'))


for group, count in (('repeat', 2), ('repeat', 5), ('equal', 2)):
    choose_rows(window, *[row for row, name in enumerate(names) if name.startswith(group)][:count])
    pick(window.list_pol, [0]), pick(window.list_elev, [0]), pick(window.list_az, [0]), window.list_freq.selectAll()
    settle(window)
    if group == 'repeat' and count == 2:
        button(window, 'phase_analysis').click()
        settle(window)
    views = window.inline_analysis.phase_view
    for name in [views.itemText(n) for n in range(views.count()) if views.itemText(n).startswith('I/Q')]:
        views.setCurrentIndex(views.findText(name))
        settle(window, .1)
        next(b for b in window.inline_analysis.findChildren(QPushButton) if b.text() == 'Update').click()
        settle(window, .3)
        look(f'{group} {count} {name}')
leave(0)
