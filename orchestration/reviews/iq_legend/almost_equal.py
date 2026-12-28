"""The I/Q views with samples that are almost the same: how long does GRIM not react?

    almost_equal.py [SPREAD ...]        with PYTHONPATH and WORK as the scripts of UPD-024_to_028/run.sh set them
    MORE=1 ...                          also: the Legend button, linked panels, a saved picture, a theme, drags, zoom, Hold

Two runs of the same target that differ by a part SPREAD of the field, such as 1e-14 for a file that was calculated twice. The plot fits
itself to the samples, so the dotted circles about zero are larger than the plot by one over SPREAD. Each case runs in a process of
its own and is stopped after LIMIT seconds (environment, 60).
"""
import os
import subprocess
import sys
import time

if len(sys.argv) < 3 or sys.argv[1] != 'one':
    spreads, limit = sys.argv[1:] or ['1e-3', '1e-9', '1e-11', '1e-12', '1e-13', '1e-14', '3e-16', '0'], float(os.environ.get('LIMIT') or 60)
    wrong = 0
    for spread in spreads:
        for view in ('I/Q repeated runs', 'I/Q overlay A / B', 'I/Q trajectory'):
            began = time.monotonic()
            try:
                said = subprocess.run([sys.executable, '-W', 'ignore', __file__, 'one', spread, view], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', timeout=limit).stdout.strip().splitlines()
                line = next((x for x in said if x.startswith('drawn')), 'NO RESULT ' + ' '.join(said[-3:])[-300:])
            except subprocess.TimeoutExpired:
                line = f'NOT DRAWN after {limit:.0f} s'
            slow = not line.startswith('drawn') or float(line.split()[2]) > 5.
            wrong += slow
            print(f'{"WRONG" if slow else "right"} differ by {spread}, {view}: {line}', flush=True)
    print(f'{wrong} WRONG', flush=True)
    raise SystemExit

from probe_kit import leave
from window import *

spread, view = float(sys.argv[2]), sys.argv[3]
window = open_window(1100, 850)
f = np.linspace(8., 12., 5)
az = np.linspace(0., 10., 11)
rng = np.random.default_rng(1)
for number in range(3):
    field = (3. + 4.j) * (1. + spread * (rng.uniform(-1, 1, (len(az), 1, len(f), 1)) + 1j * rng.uniform(-1, 1, (len(az), 1, len(f), 1))))
    add(window, RcsGrid(az, [0.], f, ['HH'], rcs=field, units=UNITS), f'run {number}')
choose_rows(window, 0, 1)
pick(window.list_pol, [0]), pick(window.list_elev, [0]), pick(window.list_freq, [0])
if view == 'I/Q repeated runs':
    pick(window.list_az, [0])
else:
    window.list_az.selectAll()
settle(window)
button(window, 'phase_analysis').click()
settle(window, .1)
views = window.inline_analysis.phase_view
began = time.monotonic()
views.setCurrentIndex(views.findText(view))
settle(window, .1)
opened = time.monotonic() - began
if window.inline_analysis.axis_combo.isVisible():
    combo = window.inline_analysis.axis_combo
    combo.setCurrentIndex(combo.findText('Azimuth'))
    settle(window, .1)
began = time.monotonic()
window.plot_canvas.draw()
again = time.monotonic() - began
began = time.monotonic()
window.resize(1100, 800)
settle(window, .1)
other = time.monotonic() - began
times = {}


def timed(name, action):
    began = time.monotonic()
    action()
    settle(window, .05)
    window.plot_canvas.draw()
    times[name] = time.monotonic() - began


def drag(x0, y0, x1, y1):
    from matplotlib.backend_bases import MouseButton, MouseEvent
    canvas = window.plot_canvas
    for name, x, y in (('button_press_event', x0, y0), ('motion_notify_event', (x0 + x1) / 2, (y0 + y1) / 2), ('motion_notify_event', x1, y1), ('button_release_event', x1, y1)):
        canvas.callbacks.process(name, MouseEvent(name, canvas, x, y, None if name.startswith('motion') else MouseButton.LEFT))


if os.environ.get('MORE'):
    first = window.plot_figure.axes[0]
    timed('Legend off', window.chk_plot_legend.click)
    timed('Legend on', window.chk_plot_legend.click)
    linked = window.inline_analysis.iq_controls.linked_checkbox
    timed('linked', lambda: linked.setChecked(True))
    timed('not linked', lambda: linked.setChecked(False))
    timed('saved', lambda: window.plot_figure.savefig(os.path.join(os.environ['WORK'], 'saved.png'), dpi=150))
    timed('Windows Classic', lambda: window._apply_application_palette('Windows Classic', persist=False))
    box = window.plot_figure.axes[0].bbox
    timed('a drag in the plot', lambda: drag(box.x0 + 40, box.y0 + 40, box.x1 - 40, box.y1 - 40))
    if window.plot_figure.axes[0].get_legend() is not None:
        place = window.plot_figure.axes[0].get_legend().get_window_extent()
        timed('legend dragged', lambda: drag((place.x0 + place.x1) / 2, (place.y0 + place.y1) / 2, box.x0 + 80, box.y0 + 80))
    button(window, 'zoom_box').click()
    timed('zoomed', lambda: drag(box.x0 + 100, box.y0 + 100, box.x0 + 220, box.y0 + 220))
    button(window, 'zoom_box').click()
    timed('another height', lambda: window.resize(1100, 700))
    timed('other rows', lambda: choose_rows(window, 1, 2))
    timed('Hold', button(window, 'hold').click)
    timed('one more with Hold', lambda: choose_rows(window, 0, 2))
ax = window.plot_figure.axes[0]
circles = [patch for patch in ax.patches if hasattr(patch, 'get_radius')]
size = max((circle.get_radius() for circle in circles), default=0.) / np.ptp(ax.get_xlim()) * ax.bbox.width
legend = ax.get_legend()
print(f'drawn in {opened:.1f} s, again {again:.1f} s, another height {other:.1f} s; radius of the circles {size:.0e} pixels, legend {legend is not None}, '
      f'{window.inline_analysis.summary.text()[:90]!r}' + ('' if not times else '; the longest of the rest: ' + ', '.join(f'{name} {seconds:.1f} s' for name, seconds in sorted(times.items(), key=lambda each: -each[1])[:4])), flush=True)
leave(0)
