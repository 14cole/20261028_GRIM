"""Two display faults that the Windows session saw: does the plot stay whole in a low window, and still while it is panned?

    ../UPD-024_to_028/run.sh CHECKOUT ../windows_two_points/low_window.py

low window: at 1280 x 673, what a maximized window has on a 1920 x 1080 screen at 150 percent, no plot may lie under the readout line or
            reach beyond its own area, and every axis label must be inside.
pan:        the plot is dragged sideways in small steps. In every picture the grabbed point must be under the mouse, and the plot must
            keep its width. Half a minute.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from matplotlib.backend_bases import MouseButton, MouseEvent
from window import RcsGrid, UNITS, add, button, choose_rows, noise, open_window, settle

window, wrong = open_window(1280, 673), 0
for seed in (1, 2):
    add(window, *noise(f'set {seed}', seed=seed))
print(f'window {window.width()} x {window.height()}')


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def plotted(name, rows=(0,)):
    choose_rows(window, *rows)
    getattr(window, f'_plot_{name}')()
    settle(window, .4)
    window.plot_canvas.draw()


for name, rows in (('azimuth_rect', (0,)), ('frequency', (0,)), ('waterfall', (0,)), ('compare', (0, 1))):
    if not hasattr(window, f'_plot_{name}'):
        print('no such plot:', name, [n for n in dir(window) if n.startswith('_plot_') and 'comp' in n][:8])
        continue
    plotted(name, rows)
    canvas, readout = window.plot_canvas, window.hover_readout
    top = lambda widget: widget.mapTo(window, widget.rect().topLeft()).y()
    covered = top(canvas) + canvas.height() - top(readout)
    renderer, height = canvas.get_renderer(), canvas.height() * canvas.devicePixelRatioF()
    lowest = min(axes.xaxis.label.get_window_extent(renderer).y0 for axes in window.plot_figure.axes if axes.get_xlabel())
    say(covered <= 0 and lowest >= -.5, f'{name:13s} plot {canvas.width()} x {canvas.height()}, {max(0, covered)} rows of it under the readout line; the lowest axis label ends {lowest:.0f} above its lower edge')

for name in ('azimuth_rect', 'frequency'):
    plotted(name)
    window._current_plot_controls()['pan'].setChecked(True) if hasattr(window, '_current_plot_controls') else button(window, 'pan').setChecked(True)
    canvas, axes = window.plot_canvas, window.plot_ax
    x, y = axes.transAxes.transform((.6, .5))
    grabbed = axes.transData.inverted().transform((x, y))
    canvas.callbacks.process('button_press_event', MouseEvent('button_press_event', canvas, x, y, MouseButton.LEFT))
    start, widths, beside = axes.get_window_extent().width, [], []
    for step in range(1, 81):
        at = x - 2. * step
        canvas.callbacks.process('motion_notify_event', MouseEvent('motion_notify_event', canvas, at, y, buttons=[MouseButton.LEFT]))
        settle(window, .03)
        canvas.draw()
        widths.append(axes.get_window_extent().width - start)
        beside.append(axes.transData.transform(grabbed)[0] - at)
    canvas.callbacks.process('button_release_event', MouseEvent('button_release_event', canvas, at, y, MouseButton.LEFT))
    button(window, 'pan').setChecked(False)
    widths, beside = np.abs(widths), np.abs(beside)
    say(beside.max() < 1 and widths.max() < 1, f'{name:13s} panned in 80 steps: {int((beside >= 1).sum())} pictures with the grabbed point beside the mouse, by up to {beside.max():.1f}; the width changes by up to {widths.max():.1f}')
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.exit(bool(wrong))
