"""Offscreen window with temporary preferences and synthetic data only."""
import logging
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
from setup_grid import np, grid
import tempfile
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
from GRIM_Backend.ui.app import GrimCutWindow
app = QApplication.instance() or QApplication([])
tmp = tempfile.TemporaryDirectory()
w = GrimCutWindow(settings=QSettings(tmp.name+'/prefs.ini', QSettings.IniFormat))
print(w._active_plot_tab, sorted(w._plot_controls_by_tab[w._active_plot_tab]))
a = np.array([0., 1., 2., 3.])
f = np.arange(9,12.)*1e9
z = np.array([[0,1,1],[1,2,2],[10,3,3],[np.nan,4,4]])
d = grid(a,f,z)
w._add_dataset_row(d,'synthetic','Synthetic',dirty=False)
w.table.selectRow(0)
app.processEvents()
w.btn_auto_plot.setChecked(False)
for item in [w.list_az,w.list_freq,w.list_elev]:
    item.selectAll()
    print(w._selected_values(item))
w.btn_frequency.click()
print(w.status.currentMessage())
print([(l.get_label(),l.get_data()) for l in w.plot_ax.lines])
from GRIM_Backend.scripting.plotting import plot_datasets


def replay(data):
    spec = w.last_python_plot_spec
    assert spec[0]=='supported', spec[0]
    fig = plot_datasets([('synthetic',data)],mode=spec[3],**spec[4])
    fig.canvas.draw()
    return fig


def select(widget,ids):
    widget.clearSelection()
    for i in ids:
        widget.item(i).setSelected(True)


def add(data):
    w._add_dataset_row(data, 'case'+str(w.table.rowCount()), 'Synthetic',dirty=False)
    w.table.selectRow(w.table.rowCount()-1)
    app.processEvents()
    for item in (w.list_az,w.list_elev,w.list_freq):
        item.selectAll()


print('replayed Hz and dB',replay(d).axes[0].lines[0].get_data())
w.btn_hold.setChecked(True)
w.btn_frequency.click()
print('hold repeat',len(w.plot_ax.lines))
select(w.list_az,[1])
w.btn_frequency.click()
print('hold add',len(w.plot_ax.lines))
w.btn_hold.setChecked(False)
w.list_az.selectAll()
w.btn_pbp.setChecked(True)
w.btn_azimuth_rect.click()
print('PBP', [l.get_ydata() for l in w.plot_ax.lines])
w.btn_pbp.setChecked(False)
a2 = np.arange(7.)
data = grid(a2,f,np.tile([.1,.1,.1,.5,1,1,.1],(3,1)).T)
add(data)
select(w.list_freq,[0])
select(w.list_az,[0,1,2,4,5,6])
w.btn_azimuth_rect.click()
l = w.plot_ax.lines[0]
print('separate runs',l.get_data(), 'native',w._marker_arrays(l))
print('script', replay(data).axes[0].lines[0].get_data())
w.btn_measure.click()
p = w.inline_analysis
print('measure choices',[(p.trace_combo.itemText(i),p.trace_combo.itemData(i) is l) for i in range(p.trace_combo.count())])
for i in range(p.trace_combo.count()):
    if p.trace_combo.itemData(i) is l:
        p.trace_combo.setCurrentIndex(i)
        p.crossing_level.setValue(-10)
        p._analyze_measure()
        print('measure gap', p._maximum_gap(), p._measurement[2])
p.deactivate()
a3 = np.array([178,179,181,182.])
data = grid(a3,f,np.ones((4,3)))
add(data)
select(w.list_freq,[0])
w.btn_azimuth_polar.click()
l = w.plot_ax.lines[0]
print('polar',l.get_data())
w.btn_markers.setChecked(True)
m1 = w._add_plot_marker(l,1)
m2 = w._add_plot_marker(l,2)
print(w._marker_text(m2,m1))
w.btn_markers.setChecked(False)
a4 = np.arange(0,361,90.)
data = grid(a4,f,np.tile([10,1,1,1,10],(3,1)).T)
add(data)
ic = w.image_analysis_controls
ic.combo_x.setCurrentIndex(ic.combo_x.findData('elevation'))
ic.combo_aggregation.setCurrentIndex(ic.combo_aggregation.findData('mean_power'))
w.btn_waterfall.click()
print(w.status.currentMessage())
for ax in w.plot_figure.axes:
    print(ax.get_title(),[mesh.get_array() for mesh in ax.collections if mesh.get_array() is not None and mesh.get_array().size<20])
print('script Waterfall',replay(data)._grim_waterfall_panels[0]['display'])
print('one per direction',10*np.log10(103/4))

# Old results must not cover a superseding request even if they finish late.
from PySide6.QtCore import QThreadPool
from GRIM_Backend.ui.sweep_export import SweepExporter
from GRIM_Backend.plotting.overlay_data import transform_points
from pathlib import Path
from PIL import Image
import json
import time


def wait_until(done,timeout=10.):
    stop = time.monotonic()+timeout
    while time.monotonic()<stop:
        app.processEvents()
        if done():
            return
        time.sleep(.01)
    raise TimeoutError(w.status.currentMessage())


add(d)
w._plot_async_threshold = 1
w.btn_frequency.click()
select(w.list_az,[1])
w.btn_frequency.click()
session = w._plot_contexts[w._active_plot_tab].session
wait_until(lambda: not session.runner.busy)
print('latest only', w.plot_ax.lines[0].get_ydata(),w.last_python_plot_spec[4]['azimuths'])
w._plot_async_threshold = 100000
w.list_az.selectAll()
select(w.list_freq,[0])
w.btn_azimuth_rect.click()
w.btn_slider.setChecked(True)
bar = w.plot_slider
bar.combo_axis.setCurrentIndex(bar.combo_axis.findData('frequency'))
w._refresh_plot_slider()
print('slider',bar._frames)
bar.btn_play.click()
wait_until(lambda: w._selected_indices(w.list_freq)=={1} and not bar._busy)
bar.stop_interaction()
print('played',w.plot_ax.lines[0].get_ydata())
folder = Path(tmp.name)/'export'
ex = SweepExporter(w,folder)
ex.start()
wait_until(lambda: ex.finished)
manifest = json.loads((folder/'manifest.json').read_text())
print('export',manifest['status'],[r['sample_rows'] for r in manifest['frames']],
      'restored',w._selected_indices(w.list_freq))
for r in manifest['frames']:
    with Image.open(folder/r['file']) as image:
        image.verify()
print('overlay mirror pivot rotate translate',transform_points([[2,1]],pivot=(1,1),mirror_x=True,
      angle_deg=90,offset=(2,3)))
QThreadPool.globalInstance().waitForDone(10000)

from setup_grid import point
from GRIM_Backend.isar.masking import prepare_mask_source,comparison_cuts
w.plot_control_tabs.setCurrentIndex(1)
print('image controls', sorted(w._plot_controls_by_tab['isar']))
a = np.linspace(-5,5,81)
f = np.linspace(9e9,11e9,201)
img = grid(a,f,point(a,f,1.5,.3))
add(img)
w.combo_isar_units.setCurrentText('m')
options = w.isar_advanced
options.scene.setChecked(True)
options.x_half.setValue(.4)
options.y_half.setValue(.4)
w.btn_isar_image.click()
wait_until(lambda: not getattr(w,'_isar_busy',False))
print(w.status.currentMessage()[:160])
mesh = w._isar_meshes[0]
source = prepare_mask_source(mesh._grim_mask_source)
print('actual UI mask limits',source.x[-1],source.y[-1])
poly = np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*.42*source.inverse['distance_scale_per_metre']
cuts = comparison_cuts(source,poly,name='case')
print('UI mask RMS', [np.sqrt(np.mean(abs(radar.rcs)**2)) for _,radar in cuts])
fig = replay(img)
print('UI/replay shapes',mesh.get_array().shape,fig.axes[0].images[0].get_array().shape)
print('ISAR replay max dB error',np.nanmax(abs(mesh.get_array()-fig.axes[0].images[0].get_array())))
