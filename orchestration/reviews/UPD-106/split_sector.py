"""A sector across the seam of a file, with "Interp Az" typed for one side of it: is the image that of the same looks stored without a seam?

A holds the sector as -90..-82 and 262..268, B as 262..278. The grid asks for the same directions each time.

    split_sector.py
"""
import sys
import warnings
from probe_kit import leave, point_targets
from window import *

warnings.simplefilter('ignore')
FREQUENCIES = np.linspace(9., 11., 21)


def file(azimuths):
    return RcsGrid(azimuths, [0.], FREQUENCIES, ['VV'], point_targets(azimuths, [0.], FREQUENCIES, ['VV']), units=UNITS)


def quiet(window):
    end = time.monotonic() + 25.
    while time.monotonic() < end:
        app.processEvents()
        timer = getattr(window, '_autoplot_timer', None)
        if not (timer is not None and timer.isActive() or getattr(window, '_ordinary_plot_pending', False) or getattr(window, '_isar_busy', False) or window._background_job_active()):
            break
        time.sleep(.004)
    for _ in range(3):
        app.processEvents()


def draw(kind):
    window.status.showMessage('')
    window._plot_controls_by_tab['isar'][kind].click()
    quiet(window)
    found = []
    for mesh in window._current_isar_image_meshes():
        values = np.ma.filled(np.ma.asarray(getattr(mesh, 'native_values', mesh.get_array()), float), np.nan)
        x, y = mesh.axes.get_xlim(), mesh.axes.get_ylim()
        found.append((mesh.axes.get_title().replace('\n', ' '), values, np.round([*x, *y], 4)))
    return found



window = open_window(1500, 900)
window._show_plot_workspace('isar')
quiet(window)
a, b = np.arange(-90., 270., 2.), np.arange(0., 360., 2.)
window.table.setRowCount(0)
add(window, file(a), 'A'), add(window, file(b), 'B')


def one(title, rows, active, numbers, low, high, way):
    choose_rows(window, active)
    window.table.setCurrentCell(active, 0, QItemSelectionModel.NoUpdate)
    choose_rows(window, *rows)
    azimuths = a if active == 0 else b
    chosen = np.flatnonzero(np.isin(np.round(azimuths, 6), numbers))
    pick(window.list_pol, [0]), pick(window.list_elev, [0]), window.list_freq.selectAll(), pick(window.list_az, chosen.tolist())
    window.combo_isar_recon.setCurrentText(way)
    window.chk_isar_aperture.setChecked(False)
    window.chk_isar_az_interp.setChecked(True)
    for spin, value in ((window.spin_isar_az_min, low), (window.spin_isar_az_max, high), (window.spin_isar_az_step, 1.)):
        spin.setValue(value)
    quiet(window)
    images = draw('isar_image')
    print(f'  {title:46s}', [f'{v.shape[0]} x {v.shape[1]} pixels, {np.round(f, 2)} m, strongest {np.nanmax(v):.2f} dB' for _t, v, f in images] or 'NOT DRAWN: ' + window.status.currentMessage()[:110], flush=True)


split, whole = [*range(-90, -80, 2), *range(262, 270, 2)], [*range(262, 280, 2)]
for way in (window.combo_isar_recon.itemText(k) for k in range(window.combo_isar_recon.count())):
    print(way)
    one('A alone, grid -90..-82', [0], 0, split, -90., -82., way)
    one('B alone, the same grid as 270..278', [1], 1, whole, 270., 278., way)
    one('A with all its azimuths, grid -90..-82', [0], 0, a, -90., -82., way)
    one('A and B, A active, grid -90..-82', [0, 1], 0, split, -90., -82., way)
leave(0)
