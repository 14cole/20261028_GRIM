"""Auto Plot on. Markers on two curves, a Mask Cut boundary and the two-point ruler, each followed by one click on empty space in the table."""
import os
import tempfile
import time
import numpy as np
from matplotlib.backend_bases import MouseEvent
from PySide6.QtCore import QPoint, QSettings, Qt
from PySide6.QtTest import QTest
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
                or getattr(w, '_isar_busy', False) or getattr(w, '_isar_pending', None) is not None
                or any(getattr(getattr(tab.inline_analysis, '_analysis_runner', None), 'busy', False) for tab in w._plot_contexts.values()))
        if not busy and time.monotonic() > begin + least:
            return
        time.sleep(.004)


def click(row, modifier=Qt.NoModifier):
    spot = QPoint(40, w.table.viewport().height() - 8) if row is None else w.table.visualItemRect(w.table.item(row, 0)).center()
    QTest.mouseClick(w.table.viewport(), Qt.LeftButton, modifier, spot)
    settle()


def press(name):
    w._plot_controls_by_tab[w._active_plot_tab][name].click()
    settle()


def click_plot(axes, *corners):
    for corner in corners:
        x, y = axes.transAxes.transform(corner)
        for kind in ('button_press_event', 'button_release_event'):
            w.plot_canvas.callbacks.process(kind, MouseEvent(kind, w.plot_canvas, x, y, button=1))
    settle()


def image():
    press('clear')
    click(0)
    w.list_az.selectAll()
    w.list_freq.selectAll()
    settle()
    w._render_plot_mode('isar_image')
    settle()


az, f = np.linspace(-20, 20, 31), np.linspace(8, 12, 31)
look = np.radians(az)[:, None]
for name, x, y in (('A', .3, .1), ('B', -.2, .2)):
    field = np.exp(4j * np.pi / 299792458. * f * 1e9 * (x * np.cos(look) + y * np.sin(look)))
    w._add_dataset_row(RcsGrid(az, [0.], f, ['VV'], rcs=field[:, None, :, None],
                               units=dict(azimuth='deg', elevation='deg', frequency='GHz')), name, '', file_name=name + '.grim')
settle()
if not w.btn_auto_plot.isChecked():
    press('auto_plot')
for mode in ('compare', 'phase_analysis'):
    press('clear')
    click(0)
    w.list_az.selectAll()
    w.list_freq.select_rows([3], clear=True)
    settle()
    both = mode == 'compare'
    if both:
        click(1, Qt.ControlModifier)
    press(mode)
    w._add_plot_marker(w._marker_lines()[0], 5)
    before = len(w._plot_marker_list())
    click(None)
    click(0)
    if both:
        click(1, Qt.ControlModifier)
    print(f'{mode:15s} markers {before}, after a click on empty space and selecting again {len(w._plot_marker_list())}')
image()
press('mask_cut')
panel = w._mask_cut_panel
click_plot(panel.ax, (.3, .3), (.7, .3), (.5, .7), (.3, .3))
before = panel.finish.isEnabled()
click(None)
print(f'Mask Cut        boundary can be finished {before}, after the click {panel.finish.isEnabled()}')
w._clear_plot()
image()
press('measure')
ruler = w.inline_analysis.image_measurement
ruler.pick_button.setChecked(True)
click_plot(ruler.axes[0], (.3, .3), (.6, .7))
before = ruler.readout.text().split('  |')[0]
click(None)
print(f'Ruler           "{before}", after the click "{ruler.readout.text().split("  |")[0]}"')
os._exit(0)
