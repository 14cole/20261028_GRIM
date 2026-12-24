"""Three points beside the legend: Sector Stats after Azimuth (Rect), panning, and Delete on an I/Q curve.

    run.sh CHECKOUT plotting_points.py [WIDTHxHEIGHT]
"""
import sys
from pathlib import Path
import numpy as np
from matplotlib.backend_bases import KeyEvent, MouseEvent
from window import RcsGrid, UNITS, add, app, button, choose_rows, open_window, settle

size = tuple(map(int, next((a for a in sys.argv[1:] if a.replace('x', '').isdigit()), '1280x673').split('x')))
window = open_window(*size, 100)
canvas = window.plot_canvas
if button(window, 'auto_plot').isChecked():
    button(window, 'auto_plot').click()


def draw(kind):
    button(window, kind).click()
    settle(window)
    canvas.draw()


def cut_off():
    """Axis titles that reach over the edge of the canvas, in pixels."""
    r, (w, h) = canvas.get_renderer(), window.plot_figure.bbox.size
    found = {}
    for label in (window.plot_ax.xaxis.label, window.plot_ax.yaxis.label):
        b = label.get_window_extent(r)
        over = max(-b.x0, -b.y0, b.x1 - w, b.y1 - h)
        if over > .5:
            found[label.get_text()] = round(float(over), 1)
    return found or 'nothing'


rng, az = np.random.default_rng(1), np.arange(-180., 181.)
for run in range(3):
    noise = .1 * (1 + .004 * rng.standard_normal((361, 1, 34, 1)) + .004 * run)
    add(window, RcsGrid(az, [0.], np.linspace(8, 12, 34), ['HH'], rcs=noise.astype(complex), units=UNITS), f'Run {run}')
choose_rows(window, 0)
window.analysis_controls.set_sector_settings(boxes=[
    dict(name=n, azimuth_band=b, frequency_band=(8e9, 12e9)) for n, b in (('Front', (-10., 10.)), ('Side', (60., 120.)))])
window.list_az.selectAll()
window.list_freq.item(3).setSelected(True)
settle(window)
for before in (None, 'azimuth_rect', 'frequency'):
    window._clear_plot()
    settle(window)
    if before:
        draw(before)
    draw('sector_stats')
    box = window.plot_ax.get_window_extent()
    print(f'Sector Stats after {before}: plot {box.width:.0f} x {box.height:.0f}, cut off: {cut_off()}')

draw('azimuth_rect')
button(window, 'pan').click()
ax = window.plot_ax


def mouse(name, x, y):
    canvas.callbacks.process(name, MouseEvent(name, canvas, x, y, button=1))


for step in ((7, 0), (0, 2), (-5, -2)):
    draw('azimuth_rect')
    b = ax.get_window_extent()
    x, y = (b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2
    mouse('button_press_event', x, y)
    grabbed = ax.transData.inverted().transform((x, y))
    for _ in range(30):
        x, y = x + step[0], y + step[1]
        mouse('motion_notify_event', x, y)
        app.processEvents()
    away = ax.transData.transform(grabbed) - (x, y)
    mouse('button_release_event', x, y)
    print(f'panned by {30 * step[0]}, {30 * step[1]} pixels: the grabbed point is {np.hypot(*away):.0f} pixels away from the mouse')
window.hide()

window = open_window(1400, 900, 100)
canvas = window.plot_canvas
freq = np.linspace(8, 12, 201)
for name, size_ in (('Baseline', 1.), ('Treated', .6)):
    add(window, RcsGrid([0.], [0.], freq, ['HH'], rcs=(size_ * np.exp(1.4j * freq * size_)).reshape(1, 1, -1, 1), units=UNITS), name)
choose_rows(window, 0, 1)
window.list_freq.selectAll()
settle(window)
button(window, 'phase_analysis').click()
settle(window)
views = window.inline_analysis.phase_view
views.setCurrentIndex(views.findText('I/Q overlay A / B'))
settle(window)
canvas.draw()
ax = window.plot_figure.axes[0]
covered = ax.get_legend().get_window_extent(canvas.get_renderer())
field = window.inline_analysis._iq_controller.series[0]['field']
places = ax.transData.transform(np.column_stack((field.real, field.imag)))
place = next(p for p in places if not covered.contains(*p))          # a click on the legend would go to its entry
for name in ('button_press_event', 'button_release_event'):
    mouse(name, *place)
canvas.callbacks.process('key_press_event', KeyEvent('key_press_event', canvas, 'delete'))
settle(window)
legend = ax.get_legend()
print('I/Q overlay, a click on curve A and Delete:', sum(type(c).__name__ == 'LineCollection' for c in ax.collections), 'curves drawn,',
      len(legend.get_texts()) if legend else 0, 'in the legend; status:', window.status.currentMessage())
draw('azimuth_rect')
line = next(a for a in window.plot_ax.lines if getattr(a, '_grim_dataset_key', None) is not None)
before = len(window.plot_ax.lines)
window._remove_plot_dataset(line._grim_dataset_key)
print('Azimuth (Rect) after it, Delete:', before, 'curves, then', len(window.plot_ax.lines), '| status:', window.status.currentMessage())
sys.stdout.flush()
sys.path.append(str(Path(__file__).resolve().parents[2] / 'checks'))
from probe_kit import leave
leave(0)
