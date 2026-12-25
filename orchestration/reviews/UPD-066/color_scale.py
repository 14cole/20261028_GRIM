"""An ISAR image of a second dataset that is 20 dB stronger: does it get its own color scale? (Older than UPD-066.)

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-066/color_scale.py
"""
import sys
from pathlib import Path

sys.path[1:1] = [str(Path(__file__).resolve().parent.parent / 'UPD-024_to_028')]
import numpy as np
from window import RcsGrid, UNITS, add, choose_rows, open_window, settle

window, rng = open_window(1550, 900), np.random.default_rng(1)
az, fr = np.arange(-20., 21., 2.), np.linspace(8, 12, 21)
field = rng.normal(size=(len(az), 1, len(fr), 1)) + 1j * rng.normal(size=(len(az), 1, len(fr), 1))
for name, factor in (('weak', 1.), ('20 dB stronger', 10.)):
    add(window, RcsGrid(az, [0.], fr, ['HH'], units=UNITS, rcs=factor * field), name)
window._show_plot_workspace('isar')
for name, plots in (('isar_image', ((0,), (1,))), ('isar_composite', ((0,), (1,)))):
    for row in plots:
        choose_rows(window, *row)
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()
        getattr(window, f'_plot_{name}')()
        settle(window, 2.)
        mesh = window._current_isar_image_meshes()[0]
        values = np.asarray(getattr(mesh, 'native_values', mesh.get_array()), float); values = values[np.isfinite(values)]
        low, high = mesh.get_clim()
        print(f"{name} of {'the weak' if row == (0,) else 'the strong'} dataset: image up to {values.max():.1f} dB, color scale {low:.1f} to {high:.1f} dB, {100 * np.mean(values > high + 1e-6):.0f} % of the image above it")
