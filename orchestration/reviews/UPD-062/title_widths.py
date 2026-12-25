"""Titles in windows of every width: do they stay in the picture, off the plot, and off each other?

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-062/title_widths.py [STEP]

Each plot with a long title is drawn anew at some widths and then resized through all of them, with the plot slider open and closed, and looked at
as GRIM leaves it, without another drawing. The width of drawn letters jumps with their size (they are fitted to the pixels), so one width that is
right proves nothing for the next. About a minute.
"""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from window import RcsGrid, UNITS, add, choose_rows, open_window, settle

step = int(sys.argv[1]) if len(sys.argv) > 1 else 23
window, wrong, looks = open_window(1550, 673), {}, 0
az, fr = np.arange(-30., 31.), np.linspace(8, 12, 31)
for name, seed in (('A body with a long name, first measurement', 1), ('A body with a long name, second measurement', 2)):
    shape, rng = (len(az), 3, len(fr), 1), np.random.default_rng(seed)
    add(window, RcsGrid(az, [0., 5., 10.], fr, ['VV'], units=UNITS, rcs=3e2 * (rng.normal(size=shape) + 1j * rng.normal(size=shape))), name)


def look(where):
    """What is wrong after a moment, and still is half a second later, when the last drawing is done for sure."""
    global looks
    looks += 1
    if faults():
        settle(window, .5)
        for what, by in faults():
            wrong.setdefault((where[0], what), []).append((by, where[1:]))


def faults():
    found = []
    figure, renderer = window.plot_figure, window.plot_canvas.get_renderer()
    boxes = []
    for title in [axes.title for axes in figure.axes] + [figure._suptitle]:
        if title is None or not title.get_text().strip():
            continue
        box = title.get_window_extent(renderer)
        out = -min(box.x0, box.y0, figure.bbox.x1 - box.x1, figure.bbox.y1 - box.y1)
        if out > 1:
            found.append(('reaches out of the picture', round(out)))
        if any(box.overlaps(each) and min(box.y1, each.y1) - max(box.y0, each.y0) > 1 for each in boxes):
            found.append(('runs into another title', 0))
        if any(min(box.y1, axes.bbox.y1) - max(box.y0, axes.bbox.y0) > 1 and box.x0 < axes.bbox.x1 and box.x1 > axes.bbox.x0 for axes in figure.axes if axes.get_visible()):
            found.append(('lies on the plot', 0))
        boxes.append(box)
    return found


started = time.time()
for tab, plots in (('plotting', (('waterfall', 1), ('waterfall', 2), ('compare', 2), ('delta_map', 2), ('range_freq', 1))),
                   ('isar', (('isar_image', 1), ('isar_composite', 1), ('az_vs_range', 1), ('isar_image', 2)))):
    window._show_plot_workspace(tab)
    window.plot_figure.set_dpi(100 * window.plot_canvas.device_pixel_ratio)
    slider = window._plot_controls_by_tab[tab]['slider']
    for name, rows in plots:
        choose_rows(window, *range(rows))
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()
        if name == 'compare':
            window.list_freq.select_rows([0], clear=True)
        window.list_elev.select_rows([0], clear=True)
        for shown in (False, True):
            slider.setChecked(shown)
            for fresh in (1550, 1280):
                window.resize(fresh, 673)
                settle(window, .1)
                getattr(window, f'_plot_{name}')()
                settle(window, .2)
                look((f'{name} of {rows}', 'as plotted', window.width(), 'slider' if shown else ''))
            for width in list(range(1280, 1551, step)) + [1100]:
                window.resize(width, 673)
                settle(window, .1)
                look((f'{name} of {rows}', 'resized', window.width(), 'slider' if shown else ''))
        slider.setChecked(False)
print(f'{looks} looks in {time.time() - started:.0f} s')
for (name, what), places in wrong.items():
    print(f'WRONG {name}: the title {what}, {len(places)} times, by up to {max(places)[0]} pixels, first at {places[0][1]}')
print('ALL RIGHT' if not wrong else f'{sum(map(len, wrong.values()))} WRONG')
