"""Drawn again without any change, does a plot stay where it is? If not, it would tremble while the mouse moves over it.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-062/same_again.py [STEP]

Every plot of both tabs, one and two datasets with long names, in windows from 1100 to 1550 wide and 600 to 900 high (every STEP pixels, 45 if not given). After the
window has settled, the plot is drawn six more times. Compared: where the axes are, and the size of the titles and labels. Two minutes.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from window import RcsGrid, UNITS, add, choose_rows, open_window, settle

step, wrong, seen = int(sys.argv[1]) if len(sys.argv) > 1 else 45, {}, 0
window = open_window(1550, 900)
az, fr = np.arange(-30., 31., 2.), np.linspace(8, 12, 21)
for name, seed in (('one', 1), ('a second dataset with a rather long name of its own', 2)):
    shape, rng = (len(az), 3, len(fr), 1), np.random.default_rng(seed)
    add(window, RcsGrid(az, [0., 5., 10.], fr, ['VV'], units=UNITS, rcs=3e2 * (rng.normal(size=shape) + 1j * rng.normal(size=shape))), name)


def state():
    figure = window.plot_figure
    texts = [axes.title for axes in figure.axes] + [axes.yaxis.label for axes in figure.axes] + ([figure._suptitle] if figure._suptitle else [])
    return np.concatenate([(axes.get_position().extents * np.tile(figure.bbox.size, 2)) for axes in figure.axes]), np.array([text.get_fontsize() for text in texts])


for tab, plots in (('plotting', (('azimuth_rect', 2), ('frequency', 2), ('waterfall', 1), ('waterfall', 2), ('compare', 2), ('delta_map', 2), ('cdf', 2), ('range_freq', 1))),
                   ('isar', (('isar_image', 1), ('isar_composite', 1), ('isar_composite', 2), ('az_vs_range', 1), ('isar_image', 2)))):
    window._show_plot_workspace(tab)
    window.plot_figure.set_dpi(100 * window.plot_canvas.device_pixel_ratio)
    for name, rows in plots:
        window.resize(1550, 900)
        choose_rows(window, *range(rows))
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()
        if name in ('azimuth_rect', 'cdf', 'compare'):
            window.list_freq.select_rows([0], clear=True)
        if name in ('waterfall', 'compare', 'delta_map', 'isar_image', 'isar_composite', 'az_vs_range', 'range_freq'):
            window.list_elev.select_rows([0], clear=True)
        settle(window, .1)
        getattr(window, f'_plot_{name}')()
        settle(window, .6 if tab == 'isar' else .3)
        worst, back = (0., ''), 0
        for width in range(1100, 1551, step):
            for height in (600, 673, 900):
                window.resize(width, height)
                settle(window, .03)
                states = []
                for _ in range(7):
                    window.plot_canvas.draw(); states.append(state())
                seen += 1
                moves = [max(np.abs(a[0] - b[0]).max(), 4 * np.abs(a[1] - b[1]).max()) for a, b in zip(states, states[1:])]
                if moves[-1] > worst[0]:
                    worst = moves[-1], f'at {width} x {height}: ' + ', '.join(f'{move:.1f}' for move in moves)
                back += moves[-1] > .3
        if worst[0] > .3:
            wrong[name, rows] = back
        print(f"{'right' if worst[0] <= .3 else 'WRONG'} {tab} {name} of {rows}: " + ('stays' if worst[0] <= .3 else f'still moves after six drawings in {back} windows, pixels from one drawing to the next {worst[1]}'), flush=True)
print(f'{seen} windows; ' + ('ALL RIGHT' if not wrong else f'{sum(wrong.values())} WRONG'))
