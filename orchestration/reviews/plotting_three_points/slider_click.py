"""Is a step of the plot slider undone when the plot is repainted before the step is drawn?

The slider waits 40 ms after a step (PlotSliderBar._debounce) before it draws. A repaint in that time puts the slider back to the
position that is still drawn (_sync_slider_position), and then the old position is drawn again. A person meets this when the next click
comes while the previous picture is still being painted.

First part: the waiting time is set to 400 ms, so that the result doesn't depend on the speed of the machine. Second part: ten clicks
in a row at the real 40 ms, on a plot that takes a while; its result depends on the machine. Exits 1 when the first part loses a step.
Run it with run.sh.
"""
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parents[1] / 'checks')]
import probe_kit
from window import RcsGrid, UNITS, add, app, choose_rows, open_window, pick, settle

rng, azimuth = np.random.default_rng(1), np.arange(-180, 180, 1.)
shape = (len(azimuth), 1, 61, 4)
grid = RcsGrid(azimuth, [0.], np.linspace(8, 12, 61), ['VV', 'HH', 'VH', 'HV'], units=UNITS,
               rcs=rng.normal(size=shape) + 1j * rng.normal(size=shape))
window = open_window()
add(window, grid, 'noise')
choose_rows(window, 0)
buttons = window._plot_controls_by_tab['plotting']
if buttons['auto_plot'].isChecked():
    buttons['auto_plot'].click()
for listing in (window.list_az, window.list_pol, window.list_elev):
    pick(listing, range(listing.count()))
pick(window.list_freq, [5])
settle(window)
buttons['azimuth_rect'].click()
settle(window)
if not buttons['slider'].isChecked():
    buttons['slider'].click()
settle(window)
bar, lost, steps = window.plot_slider, 0, 0


def drawn():
    return [window.list_freq.row(item) for item in window.list_freq.selectedItems()]


def step(how, act, repaint, expected):
    global lost, steps
    act()
    if repaint:
        window.plot_canvas.draw()
    settle(window, .9)
    good = drawn() == [expected] and bar.slider.value() == expected
    lost, steps = lost + (not good), steps + 1
    print(f'{how:16s} {"then a repaint" if repaint else "undisturbed":14s} | expected position {expected:2d}, slider at {bar.slider.value():2d}, '
          f'drawn {drawn()} | {"right" if good else "LOST"}')


bar._debounce.setInterval(400)
for repaint in (False, True, False, True):
    step('Next', bar.btn_next.click, repaint, drawn()[0] + 1)
for repaint in (False, True):
    position = drawn()[0] + 7
    step('drag the slider', lambda: bar.slider.setValue(position), repaint, position)
bar._debounce.setInterval(40)

for pause in (.05, .1, .2):
    first, clicks = drawn()[0], 10
    for number in range(clicks):
        end = time.monotonic() + pause
        while time.monotonic() < end:
            app.processEvents()
        bar.btn_next.click()
    settle(window, 1.)
    print(f'{clicks} clicks, {pause * 1000:.0f} ms apart, waiting time as in GRIM: moved by {drawn()[0] - first}')
print('all right' if not lost else f'{lost} of {steps} steps lost')
probe_kit.leave(1 if lost else 0)
