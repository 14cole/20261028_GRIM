"""Auto Plot on, an outline drawn on an ISAR image and a marker on a curve. Then one click on empty space in the dataset table."""
import os
import tempfile
import time
import numpy as np
from PySide6.QtCore import QItemSelectionModel, QPoint, QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.app import GrimCutWindow
app = QApplication([])
w = GrimCutWindow(settings=QSettings(os.path.join(tempfile.mkdtemp(), 'g.ini'), QSettings.IniFormat))
w.resize(1400, 900)
w.show()


def settle(least=.4):
    begin = time.monotonic()
    while time.monotonic() < begin + 20:
        app.processEvents()
        timer = getattr(w, '_autoplot_timer', None)
        busy = (timer is not None and timer.isActive()) or getattr(w, '_ordinary_plot_pending', False) or w._background_job_active()
        if not busy and time.monotonic() > begin + least:
            return
        time.sleep(.004)


def click(row):
    spot = QPoint(40, w.table.viewport().height() - 8) if row is None else w.table.visualItemRect(w.table.item(row, 0)).center()
    QTest.mouseClick(w.table.viewport(), Qt.LeftButton, Qt.NoModifier, spot)
    settle()


def state(step):
    print(f'{step:28s} selected {len(w.table.selectionModel().selectedRows())}, outlines {len(w.spatial_overlays.paths)}, '
          f'markers {len(w._plot_marker_list())}')


az, f = np.linspace(-20, 20., 41), np.linspace(8, 12, 41)
look = np.radians(az)[:, None]
field = np.exp(4j * np.pi / 299792458. * f * 1e9 * (.3 * np.cos(look) + .1 * np.sin(look)))
w._add_dataset_row(RcsGrid(az, [0.], f, ['VV'], rcs=field[:, None, :, None], units=dict(azimuth='deg', elevation='deg', frequency='GHz')),
                   'A', '', file_name='A.grim')
settle()
click(0)
w.list_az.selectAll()
w.list_freq.selectAll()
settle()
if not w.btn_auto_plot.isChecked():
    w._plot_controls_by_tab['plotting']['auto_plot'].click()
w._render_plot_mode('isar_image')
settle(1.)
w.spatial_overlays.add_points([(0, 0), (5, 0), (5, 5)], name='CAD outline', length_unit='in')
settle()
state('outline drawn')
click(None)
state('click on empty space')
click(0)
state('dataset selected again')
w.list_freq.select_rows([0], clear=True)
settle()
w._plot_controls_by_tab['plotting']['azimuth_rect'].click()
settle()
curve = next(line for line in w.plot_ax.lines if getattr(line, '_grim_dataset_key', None) is not None)
w._add_plot_marker(curve, 5)
state('marker on a curve')
click(None)
click(0)
state('empty space, dataset again')
os._exit(0)
