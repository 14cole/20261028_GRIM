"""Plotting: click on a curve in every view of the analysis tools. Right: the curve is highlighted, and no error."""
import logging, os, sys, tempfile, time, traceback
import numpy as np
from matplotlib.backend_bases import MouseEvent
from PySide6.QtCore import QItemSelectionModel, QSettings
from PySide6.QtWidgets import QApplication
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.app import GrimCutWindow
app = QApplication([])
w = GrimCutWindow(settings=QSettings(os.path.join(tempfile.mkdtemp(), 'g.ini'), QSettings.IniFormat))
w.resize(1500, 1000)
w.show()


def settle(least=.25):
    begin = time.monotonic()
    while time.monotonic() < begin + 20:
        app.processEvents()
        timer = getattr(w, '_autoplot_timer', None)
        busy = ((timer is not None and timer.isActive()) or getattr(w, '_ordinary_plot_pending', False)
                or any(getattr(getattr(tab.inline_analysis, '_analysis_runner', None), 'busy', False) for tab in w._plot_contexts.values()))
        if not busy and time.monotonic() > begin + least:
            return
        time.sleep(.004)


az, f = np.linspace(-20, 20, 41), np.linspace(8, 12, 21)
for name, shift in (('A', 0.), ('B', .3)):
    field = np.exp(1j * (4 * np.pi * f[None, :] / .3 * np.cos(np.radians(az[:, None])) + shift))[:, None, :, None] * (1 + shift * np.cos(np.radians(8 * az)))[:, None, None, None]
    w._add_dataset_row(RcsGrid(az, [0.], f, ['VV'], rcs=field, units=dict(azimuth='deg', elevation='deg', frequency='GHz')), name, '', file_name=f'{name}.grim')
table = w.table
for row in (0, 1):
    table.selectionModel().select(table.model().index(row, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows)
settle()
controls = w._plot_controls_by_tab['plotting']
controls['phase_analysis'].click()
settle()
panel, errors = w.inline_analysis, []
w.plot_canvas.callbacks.exception_handler = lambda error: errors.append(f'{type(error).__name__}: {error}')
for index in range(panel.phase_view.count()):
    panel.phase_view.setCurrentIndex(index)
    settle(.5)
    clicked, marked = 0, 0
    errors.clear()
    for axes in w.plot_figure.axes:
        for line in [one for one in axes.lines if getattr(one, '_grim_dataset_key', None) is not None][:3]:
            x, y = (np.asarray(v, float) for v in line.get_data())
            good = np.flatnonzero(np.isfinite(x) & np.isfinite(y))
            if not good.size:
                continue
            at = line.get_transform().transform((x[good[good.size // 2]], y[good[good.size // 2]]))
            w.plot_canvas.callbacks.process('button_press_event', MouseEvent('button_press_event', w.plot_canvas, *at, button=1))
            w.plot_canvas.callbacks.process('button_release_event', MouseEvent('button_release_event', w.plot_canvas, *at, button=1))
            clicked += 1
            marked += bool(line.get_path_effects())
    print(f'{panel.phase_view.itemText(index):32} {clicked} curves clicked, {marked} highlighted, errors: {sorted(set(errors)) or "none"}')
