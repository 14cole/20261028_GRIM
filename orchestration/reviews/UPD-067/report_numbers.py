"""Is every number and label in the picture for a report dark on its white ground, in all plots and from windows of many sizes?

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-067/report_numbers.py [PLOT,PLOT]

The report recolors what is drawn at one resolution and saves at another, where an axis can have one more number. This notes the color of every text at
the moment when it is drawn into the picture, for all plots, with one to eight images side by side, on screens at 100 and 150 percent. The size of the
window doesn't matter here: the report draws the plot at its own size.
"""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.figure import Figure
from matplotlib.text import Text
from PySide6.QtWidgets import QMessageBox
from GRIM_Backend.reports.figure_capture import PlotFigureSource
from window import RcsGrid, UNITS, add, choose_rows, open_window, settle

if len(sys.argv) > 1 and Path(sys.argv[1]).is_dir():
    del sys.argv[1]
QMessageBox.warning = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Discard)
seen, saving, save, draw = [], [], Figure.savefig, Text.draw


def watched_save(self, *args, **options):
    saving.append(True)
    try:
        return save(self, *args, **options)
    finally:
        saving.pop()


def watched_draw(self, *args, **options):
    """What is drawn into the picture is noted at that moment: after the saving, the axes have the numbers of the screen's resolution again."""
    if saving and self.get_visible() and self.get_text().strip():
        seen.append((np.mean(to_rgb(self.get_color())), self.get_text()))
    return draw(self, *args, **options)


Figure.savefig, Text.draw = watched_save, watched_draw
window = open_window(1550, 900)
window.analysis_controls._sector_boxes = [{'name': 'left', 'azimuth_band': (-20., 0.), 'frequency_band': (8e9, 12e9)}]      # Sector Statistics asks for a box otherwise
az, el, fr = np.arange(-20., 21., 2.), np.array([0., 5., 10.]), np.linspace(8, 12, 21)
for seed, name in enumerate(('box', 'Fuselage section aft of frame 23, coated, run 7', 'calibrated_range_data_2026-11-30T14-05_target_A17_rev3', 'short', 'the last', 'WWWW WWW', 'x', 'y 2')):
    shape, rng = (len(az), len(el), len(fr), 2), np.random.default_rng(seed)
    add(window, RcsGrid(az, el, fr, ['HH', 'VV'], units=UNITS, rcs=rng.normal(size=shape) + 1j * rng.normal(size=shape)), name)
IMAGES = {'waterfall': 'plotting', 'isar_image': 'isar', 'az_vs_range': 'isar'}
PLOTS = {name: 'plotting' for name in ('azimuth_rect', 'azimuth_polar', 'frequency', 'elevation_sweep', 'compare', 'cdf', 'sector_stats', 'range_freq', 'delta_map')} | IMAGES | {'isar_composite': 'isar'}
wrong = 0
for name in sys.argv[1].split(',') if len(sys.argv) > 1 else PLOTS:
    tab, light, looks, numbers, began = PLOTS[name], [], 0, 0, time.time()
    window._show_plot_workspace(tab)
    for rows in (1, 2, 3, 4, 5, 8) if name in IMAGES else (2,) if name in ('compare', 'delta_map') else (1, 2):
        choose_rows(window, *range(rows))
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()
        window.list_pol.select_rows([0], clear=True)
        if name != 'elevation_sweep':
            window.list_elev.select_rows([0], clear=True)
        if name in ('azimuth_rect', 'azimuth_polar', 'elevation_sweep', 'compare', 'cdf'):
            window.list_freq.select_rows([0], clear=True)
        if name in ('frequency', 'elevation_sweep'):
            window.list_az.select_rows([10], clear=True)
        for shared in (True, False) if name in IMAGES and rows > 1 else (True,):
            window.chk_colorbar_shared.setChecked(shared); settle(window, .05)
            window.last_plot_mode = None
            getattr(window, f'_plot_{name}')()
            for _ in range(60):
                settle(window, .1)
                if window.last_plot_mode == name and (name not in IMAGES or len(window.plot_axes or [0]) == rows):
                    break
            else:
                print(f'WRONG {name} of {rows}: nothing was plotted: {window.status.currentMessage()}'); wrong += 1; continue
            settle(window, .2)
            for scale in (1., 1.5):
                window.plot_figure.set_dpi(100 * scale); window.plot_canvas.draw(); seen.clear()
                for _ in range(100):                                    # an ISAR image takes a moment
                    try:
                        PlotFigureSource(window).capture(tab)
                        break
                    except ValueError:
                        settle(window, .1); window.plot_canvas.draw(); seen.clear()
                else:
                    raise RuntimeError(f'{name}: no picture for the report')
                looks += 1; numbers += len(seen)
                light += [f"{text!r} with {rows}{'' if shared else ', own scales'}, at {100 * scale:g} %" for bright, text in seen if bright > .45]
            window.plot_figure.set_dpi(100)
    wrong += bool(light)
    print(f"{'WRONG' if light else 'right'} {name}: {looks} report pictures with {numbers} numbers and labels, {len(light)} of them light on white"
          + (': ' + '; '.join(light[:4]) if light else '') + f' ({time.time() - began:.0f} s)', flush=True)
window.close()
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
