"""Is a plot's picture for a report the same from every window, and does taking it leave the plot in the window as it was?

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-062/report_pictures.py [FOLDER]

Every plot of both tabs is drawn in a window of 1550 x 900 and captured for the PPT tab, then the window goes to 1150 x 600 and to 1280 x 673 without a new
plot, and it is captured again. With a FOLDER the first pictures are kept there; if the folder holds pictures of another checkout already, they are compared.
A minute.
"""
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from matplotlib.image import imread, imsave
from GRIM_Backend.reports.figure_capture import PlotFigureSource
from window import RcsGrid, UNITS, add, choose_rows, open_window, settle

folder, wrong = Path(sys.argv[1]) if len(sys.argv) > 1 else None, 0
window = open_window(1550, 900)
az, fr = np.arange(-30., 31.), np.linspace(8, 12, 31)
for name, seed in (('one', 1), ('a second dataset with a rather long name of its own', 2)):
    shape, rng = (len(az), 3, len(fr), 1), np.random.default_rng(seed)
    add(window, RcsGrid(az, [0., 5., 10.], fr, ['VV'], units=UNITS, rcs=3e2 * (rng.normal(size=shape) + 1j * rng.normal(size=shape))), name)
window.analysis_controls._sector_boxes = [{'name': 'left', 'azimuth_band': (-20., 0.), 'frequency_band': (8e9, 12e9)}]


def picture(tab):
    for _ in range(100):                                    # an ISAR image takes a moment
        try:
            PlotFigureSource(window).capture(tab)
            break
        except ValueError:
            settle(window, .1)
    for _ in range(3):                                      # after a change of size the letters settle with the second drawing
        window.plot_canvas.draw()
    before = np.asarray(window.plot_canvas.buffer_rgba()).copy()
    image = imread(io.BytesIO(PlotFigureSource(window).capture(tab)[1].image_png))
    for _ in range(3):
        window.plot_canvas.draw()
    after = np.asarray(window.plot_canvas.buffer_rgba())
    return image, before.shape == after.shape and 100 * np.mean(np.abs(before.astype(int) - after).max(axis=2) > 8)


def off(one, other):
    return 100. if one.shape != other.shape else 100 * np.mean(np.abs(one[..., :3] - other[..., :3]).max(axis=2) > .03)


for tab, plots in (('plotting', (('azimuth_rect', 2), ('azimuth_polar', 2), ('frequency', 2), ('elevation_sweep', 2), ('waterfall', 1), ('waterfall', 2), ('compare', 2),
                                 ('delta_map', 2), ('sector_stats', 2), ('cdf', 2), ('range_freq', 1))),
                   ('isar', (('isar_image', 1), ('isar_composite', 1), ('isar_composite', 2), ('az_vs_range', 1), ('isar_image', 2)))):
    window._show_plot_workspace(tab)
    window.plot_figure.set_dpi(100 * window.plot_canvas.device_pixel_ratio)
    for name, rows in plots:
        window.resize(1550, 900)
        choose_rows(window, *range(rows))
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()
        if name in ('azimuth_rect', 'azimuth_polar', 'elevation_sweep', 'cdf', 'compare'):
            window.list_freq.select_rows([0], clear=True)
        if name in ('waterfall', 'compare', 'delta_map', 'isar_image', 'isar_composite', 'az_vs_range', 'range_freq', 'sector_stats'):
            window.list_elev.select_rows([0], clear=True)
        settle(window, .1)
        getattr(window, f'_plot_{name}')()
        settle(window, .3)
        shots, changed = [], []
        picture(tab)
        for size in ((1550, 900), (1150, 600), (1280, 673)):
            window.resize(*size)
            settle(window, .2)
            image, on_screen = picture(tab)
            shots.append(image); changed.append(on_screen)
        between = [off(shots[0], shot) for shot in shots[1:]]
        other, file = None, folder and folder / f'{tab}_{name}_{rows}.png'
        if file and file.exists():
            other = off(imread(file), shots[0])
        elif file:
            folder.mkdir(exist_ok=True); imsave(file, shots[0])
        right = max(between) < .05 and max(changed) < .05
        wrong += not right
        print(f"{'right' if right else 'WRONG'} {tab} {name} of {rows}: from a small window {between[0]:.2f} and {between[1]:.2f} % of the pixels differ; in the window {max(changed):.2f} % changed by it"
              + ('' if other is None else f'; {other:.2f} % other than the pictures in {folder.name}'), flush=True)
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
