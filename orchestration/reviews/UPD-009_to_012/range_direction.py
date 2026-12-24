"""The same point, stored as GHOST 2-D, Assembly/SENTRi and undeclared data: on which side of the origin is it drawn?

The point lies 0.6 m from the origin toward azimuth 0, so seen from azimuth 0 it is nearer to the radar than the origin.
Every file holds the same field, exp(+j2k X cos(azimuth)); only the declared origin of the data differs. The last column asks the
Time Gate, which counts metres as positive away from the radar: how much of the point is left between 0.4 and 0.8 m on either side?
Run it with run.sh.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parents[1] / 'checks')]
import probe_kit
from window import RcsGrid, UNITS, add, button, choose_rows, open_window, pick, settle

from GRIM_Backend.datasets.constants import SENTRI_FAR_FIELD_METADATA

X = .6
azimuth, frequency = np.arange(-6., 6.01, .25), np.linspace(8., 12., 161)
k = 2 * np.pi * frequency * 1e9 / 299792458.
field = np.exp(2j * k * X * np.cos(np.radians(azimuth))[:, None])[:, None, :, None]
grids = {
    'GHOST 2-D': RcsGrid(azimuth, [0.], frequency, ['VV'], rcs=field.copy(), units=UNITS, extra=dict(imaging_coordinate_convention='ghost_2d_positive_cos_sin_v1')),
    'Assembly or SENTRi': RcsGrid(azimuth, [0.], frequency, ['VV'], rcs=field.copy(), units=dict(UNITS, phase_reference=SENTRI_FAR_FIELD_METADATA['phase_reference'])),
    'undeclared': RcsGrid(azimuth, [0.], frequency, ['VV'], rcs=field.copy(), units=UNITS),
}
from GRIM_Backend.datasets.transforms import time_gate
from GRIM_Backend.isar.source_frame import is_ghost_frame, source_frame
for name, grid in grids.items():
    print(name, '| frame:', source_frame(grid), '| treated as GHOST:', is_ghost_frame(grid))
window = open_window()
for name, grid in grids.items():
    add(window, grid, name)
settle(window)
buttons = window._plot_controls_by_tab['isar']
if buttons['auto_plot'].isChecked():
    buttons['auto_plot'].click()
for row, name in enumerate(grids):
    choose_rows(window, row)
    for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
        pick(listing, range(listing.count()))
    settle(window)
    line = f'{name:19s}'
    for plot in ('az_vs_range', 'isar_image'):
        buttons[plot].click()
        settle(window, 2.)
        window.plot_canvas.draw()
        mesh = max((c for ax in window.plot_figure.axes for c in (*ax.collections, *ax.images)), key=lambda c: np.size(c.get_array()))
        values, ax = np.ma.filled(mesh.get_array().astype(float), -999.), mesh.axes
        if hasattr(mesh, 'get_coordinates'):
            corners = mesh.get_coordinates()
            x, y = corners[0, :, 0], corners[:, 0, 1]
            x, y = (x[:-1] + x[1:]) / 2, (y[:-1] + y[1:]) / 2
        else:
            left, right, bottom, top = mesh.get_extent()
            x, y = np.linspace(left, right, values.shape[1]), np.linspace(*((bottom, top) if mesh.origin == 'lower' else (top, bottom)), values.shape[0])
        values = values.reshape(len(y), len(x))
        if plot == 'az_vs_range':
            middle = np.argmin(abs(x))
            line += f' | Azimuth vs. Downrange, azimuth 0: {y[values[:, middle].argmax()]:+.2f} on "{ax.get_ylabel()}"'
        else:
            i, j = np.unravel_index(values.argmax(), values.shape)
            line += f' | ISAR: {ax.get_xlabel()} {x[j]:+.2f}, {ax.get_ylabel()} {y[i]:+.2f}'
    kept = [10 * np.log10(np.nanmean(time_gate(grid, start_m=a, stop_m=b).power)) for a, b in ((.4, .8), (-.8, -.4))]
    print(line + f' | Time Gate +0.4 to +0.8 m keeps {kept[0]:.1f} dB, -0.8 to -0.4 m keeps {kept[1]:.1f} dB')
probe_kit.leave(0)
