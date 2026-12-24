"""The real window without a display, with one or more small datasets, for the scripts of this folder."""
import faulthandler
import os
import tempfile
import time
from pathlib import Path

faulthandler.enable()
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import numpy as np
from PySide6.QtCore import QItemSelectionModel, QSettings
from PySide6.QtWidgets import QApplication
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.app import GrimCutWindow

UNITS = dict(azimuth='deg', elevation='deg', frequency='GHz')
app = QApplication([])
work = Path(os.environ.get('WORK') or tempfile.mkdtemp())


def open_window(width=1400, height=900, dpi=None):
    window = GrimCutWindow(settings=QSettings(str(work / 'grim.ini'), QSettings.IniFormat))
    window.resize(width, height)
    window.show()
    if dpi:
        window.plot_figure.set_dpi(dpi)
    return window


def noise(name, frequencies=81, seed=1):
    """A dataset whose curves all differ."""
    rng, az = np.random.default_rng(seed), np.arange(-20, 20.5, 1.)
    shape = (len(az), 1, frequencies, 1)
    return RcsGrid(az, [0.], np.linspace(8, 12, frequencies), ['VV'], units=UNITS,
                   rcs=rng.normal(size=shape) + 1j * rng.normal(size=shape)), name


def add(window, grid, name):
    window._add_dataset_row(grid, name, '', file_name=f'{name}.grim')


def settle(window, seconds=.6):
    end = time.monotonic() + seconds
    while time.monotonic() < end or window._background_job_active():
        app.processEvents()
        time.sleep(.004)


def choose_rows(window, *rows):
    window.table.clearSelection()
    for row in rows:
        window.table.selectionModel().select(window.table.model().index(row, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows)
    settle(window)


def pick(listing, rows):
    listing.clearSelection()
    for row in rows:
        listing.item(row).setSelected(True)


def button(window, name):
    return window._plot_controls_by_tab['plotting'][name]
