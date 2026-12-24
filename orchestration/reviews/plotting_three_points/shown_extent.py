"""How much of the scene does the ISAR tab show and call "unambiguous", and how much do the samples support?

Samples with azimuth step da and frequency step df support +-c/(4 f da) in cross-range, smallest at the highest frequency f, and
+-c/(4 df) in range. A point farther out reads too low at its own place and appears again on the other side of the image. Three cases:
Accurate PFA on a wide band, the same with a finer azimuth grid ("Interp Az"), and Accurate PFA on a wide aperture. Exits 1 when the
window shows more than the samples support without an entered scene size, or states a larger limit. Run it with run.sh.
"""
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parents[1] / 'checks')]
import probe_kit
from window import RcsGrid, UNITS, add, app, choose_rows, open_window, pick, settle

C = 299792458.
window, bad = open_window(), 0
buttons = window._plot_controls_by_tab['isar']


def show(label, azimuth, frequency, point, grid_step=None):
    """One point at the origin (0 dB) and one of -6 dB at `point` (cross-range, range)."""
    global bad
    k, a = 4 * np.pi * frequency * 1e9 / C, np.radians(azimuth)[:, None]
    field = 1 + .5 * np.exp(-1j * k * (point[0] * np.sin(a) + point[1] * np.cos(a)))
    add(window, RcsGrid(azimuth, [0.], frequency, ['VV'], rcs=field[:, None, :, None], units=UNITS), label)
    settle(window)
    buttons['isar_image'].setEnabled(True)
    if buttons['auto_plot'].isChecked():
        buttons['auto_plot'].click()
    choose_rows(window, window.table.rowCount() - 1)
    for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
        pick(listing, range(listing.count()))
    window.combo_isar_recon.setCurrentIndex(next(i for i in range(window.combo_isar_recon.count()) if 'Accurate' in window.combo_isar_recon.itemText(i)))
    window.combo_isar_units.setCurrentText('m')
    window.chk_isar_az_interp.setChecked(False)
    if grid_step:
        window.spin_isar_az_min.setValue(azimuth[0]); window.spin_isar_az_max.setValue(azimuth[-1]); window.spin_isar_az_step.setValue(grid_step)
        window.chk_isar_az_interp.setChecked(True)
    settle(window)
    buttons['isar_image'].click()
    settle(window, 2.)
    mesh = window._isar_meshes[0]
    ax = mesh.axes
    shown = max(map(abs, ax.get_xlim())), max(map(abs, ax.get_ylim()))
    support = (C / (4 * frequency[-1] * 1e9 * np.radians(np.diff(azimuth).mean())), C / (4 * np.diff(frequency).mean() * 1e9))
    said = re.search(r'unambiguous \|x\|≤([\d.]+), \|r\|≤([\d.]+)', window.status.currentMessage())
    stated = tuple(float(value) for value in said.groups()) if said else (np.nan, np.nan)
    good = all(s <= limit * 1.02 for s, limit in zip((*shown, *stated), (*support, *support)))
    bad += not good
    print(f'{label}\n   samples support +-{support[0]:.2f} by +-{support[1]:.2f} m | the window shows +-{shown[0]:.2f} by +-{shown[1]:.2f} m and '
          f'states +-{stated[0]:g} by +-{stated[1]:g} m | {"right" if good else "TOO MUCH"}')
    left, right, bottom, top = mesh.get_extent()
    level = np.ma.filled(mesh.get_array().astype(float), -999.)
    level = (level if mesh.origin == 'lower' else level[::-1]).T
    x, y = (first + (np.arange(count) + .5) * (last - first) / count
            for first, last, count in ((left, right, level.shape[0]), (min(bottom, top), max(bottom, top), level.shape[1])))
    near = level[np.ix_(abs(x - point[0]) < .25, abs(y - point[1]) < .25)]
    rest = np.where((abs(x)[:, None] < .6) & (abs(y)[None] < .6) | (abs(x - point[0])[:, None] < .6) & (abs(y - point[1])[None] < .6), -999., level)
    i, j = np.unravel_index(rest.argmax(), rest.shape)
    print(f'   the -6 dB point at {point[0]:g}, {point[1]:g} m reads {near.max() if near.size else float("nan"):.1f} dB there; '
          f'strongest false point {rest[i, j]:.1f} dB at {x[i]:+.2f}, {y[j]:+.2f} m')


show('Accurate PFA, 8 to 12 GHz, 0.1 degree steps', np.linspace(-5, 5, 101), np.linspace(8, 12, 61), (4.8, 0.))
show('the same with a finer azimuth grid: 0.2 degree steps, grid 0.05 degrees', np.linspace(-5, 5, 51), np.linspace(9, 11, 61), (2.93, 0.), .05)
show('Accurate PFA on a 40 degree aperture, 9.5 to 10.5 GHz', np.linspace(-20, 20, 401), np.linspace(9.5, 10.5, 61), (0., 5.4))
print('all right' if not bad else f'{bad} of 3 pictures show or state too much')
probe_kit.leave(1 if bad else 0)
