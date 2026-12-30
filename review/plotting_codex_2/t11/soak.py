"""Headless real-window exercise, one process per scale, no personal settings."""
import json, logging, os, sys, tempfile, time
from pathlib import Path
from unittest.mock import patch

import numpy as np
import psutil
from PySide6.QtCore import QSettings, QThreadPool
from PySide6.QtWidgets import QApplication, QMessageBox
from matplotlib.backend_bases import MouseEvent
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.app import GrimCutWindow
from GRIM_Backend.ui.sweep_export import SweepExporter

logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
app = QApplication.instance() or QApplication([])
tmp = tempfile.TemporaryDirectory()
w = GrimCutWindow(settings=QSettings(tmp.name+'/prefs.ini', QSettings.IniFormat))
w.resize(1150,800)
w.show()
app.processEvents()
scale = round(100*w.devicePixelRatioF())
print('scale',scale,flush=True)
a = np.linspace(-5,5,21)
f = np.linspace(9e9,11e9,9)
# Unit phase center always peaks at origin and gives a flat spectrum.
# Two additional targets vary by sample so stale requests are observable.
def amp(i):
    return 10**((8*i + (i>0)*(.4*a[:,None]+2*(f/1e9-10)))/20)
for i in range(3):
    d = RcsGrid(a,[0.],f,['HH'],rcs=amp(i)[:,None,:,None].astype(complex),
                units=dict(azimuth='deg',elevation='deg',frequency='Hz'))
    w._add_dataset_row(d,'scene'+str(i),'Synthetic',dirty=False)
w.btn_auto_plot.setChecked(False)
w._plot_async_threshold = 1


def wait(done):
    end = time.monotonic()+20
    while time.monotonic()<end:
        app.processEvents()
        if done():
            app.processEvents()
            if done():
                return
        time.sleep(.01)
    raise TimeoutError(w.status.currentMessage())


def select(i,j):
    w.table.selectRow(i)
    w.list_az.selectAll()
    w.list_elev.selectAll()
    w.list_freq.clearSelection()
    w.list_freq.item(j).setSelected(True)


def idle():
    return not getattr(w._plot_contexts['plotting'].session.runner,'busy',False)


def check(i,j):
    lines = [l for l in w.plot_ax.lines if l.get_label().startswith('scene'+str(i)+' ')]
    if not lines:
        print(w.status.currentMessage(),[l.get_label() for l in w.plot_ax.lines],file=sys.stderr)
        return 999.
    def error(l):
        x,y = l.get_data()
        if len(x)!=len(a) or not np.allclose(x,a):
            return 998.
        return float(np.max(abs(y-20*np.log10(amp(i)[:,j]))))
    return min(map(error,lines))


def image(cut):
    w.plot_control_tabs.setCurrentIndex(1)
    w.btn_auto_plot.setChecked(False)
    select(0,0)
    w.list_freq.selectAll()
    w.combo_isar_units.setCurrentText('m')
    w.status.clearMessage()
    w.btn_isar_image.click()
    wait(lambda:'image updated' in w.status.currentMessage())
    err = abs(np.nanmax(w._isar_meshes[0].native_values))
    if cut:
        w.btn_mask_cut.click()
        panel = w._mask_cut_panel
        wait(panel.load_button.isEnabled)
        canvas = w.plot_canvas
        canvas.draw()
        for place in [(-.4,-.20),(.4,-.20),(.4,.20),(-.4,.20),(-.4,-.20)]:
            for kind in ('motion_notify_event','button_press_event','button_release_event'):
                canvas.callbacks.process(kind,MouseEvent(kind,canvas,*panel.ax.transData.transform(place),
                                                          button=None if kind.startswith('motion') else 1))
        if not panel.finish.isEnabled():
            print(panel.ax.get_xlim(),panel.ax.get_ylim(),panel.vertices,panel.details.text(),file=sys.stderr)
            raise RuntimeError('cut polygon not accepted')
        w.status.clearMessage()
        panel.finish.click()
        wait(lambda:'image updated' in w.status.currentMessage())
        assert w.table.rowCount()==4
        err = max(err,abs(np.nanmax(w._isar_meshes[0].native_values)))
        with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):
            w.btn_dataset_delete.click()
        assert w.table.rowCount()==3
    w.plot_control_tabs.setCurrentIndex(0)
    return float(err)


queued = 0

def run(kind,i,j,other):
    if kind in ('cut','image'):
        return image(kind=='cut')
    select(i,j)
    if kind=='undo':
        w.btn_dataset_delete.click()
        assert w.table.rowCount()==2
        w.action_dataset_undo_delete.trigger()
        assert w.table.rowCount()==3
        select(i,j)
    if kind in ('race','tabs','hold'):
        select(other,j)
        global queued
        if kind!='hold':
            w.list_freq.selectAll()
        w.btn_azimuth_rect.click()
        queued += int(not idle())
        if kind=='tabs':
            w.plot_control_tabs.setCurrentIndex(1)
            app.processEvents()
            w.plot_control_tabs.setCurrentIndex(0)
        if kind=='hold':
            wait(idle)
            old = check(other,j)
            w.btn_hold.setChecked(True)
        select(i,j)
    w.btn_azimuth_rect.click()
    wait(idle)
    err = check(i,j)
    if kind=='hold':
        err = max(err,old,check(other,j))
        w.btn_hold.setChecked(False)
    if kind in ('play','export'):
        w.btn_slider.setChecked(True)
        bar = w.plot_slider
        bar.combo_axis.setCurrentIndex(bar.combo_axis.findData('frequency'))
        w._refresh_plot_slider()
        if kind=='play':
            bar.btn_play.click()
            wait(lambda:w._selected_indices(w.list_freq)!={j} and not bar._busy)
            bar.stop_interaction()
            wait(idle)
            j, = w._selected_indices(w.list_freq)
        else:
            with tempfile.TemporaryDirectory() as td:
                folder = Path(td)/'export'
                ex = SweepExporter(w,folder)
                ex.start()
                wait(lambda:ex.finished)
                meta = json.loads((folder/'manifest.json').read_text())
                assert meta['status']=='complete' and len(meta['frames'])==len(f)
        err = max(err,check(i,j))
        w.btn_slider.setChecked(False)
    return err


if __name__=='__main__':
    rng = np.random.default_rng(81+scale)
    proc = psutil.Process()
    start = time.monotonic()
    total = float(sys.argv[1])
    delay = float(sys.argv[2])
    actions = ['race','tabs','hold','undo','play','image','cut','export']
    n = 0
    print('n,elapsed_s,rss_MiB,action,scene,freq,error_db,seconds,queued_total',flush=True)
    while time.monotonic()-start<total:
        kind = actions[n] if n<len(actions) else rng.choice(actions,p=[.26,.19,.12,.10,.12,.13,.06,.02])
        i,j = int(rng.integers(3)),int(rng.integers(len(f)-1))
        t = time.monotonic()
        (i,j) = (0,0) if kind in ('image','cut') else (i,j)
        e = run(kind,i,j,(i+1)%3)
        app.processEvents()
        print(f'{n},{time.monotonic()-start:.2f},{proc.memory_info().rss/2**20:.2f},{kind},{i},{j},{e:.8g},{time.monotonic()-t:.3f},{queued}',flush=True)
        n += 1
        end = time.monotonic()+delay
        while time.monotonic()<end:
            app.processEvents()
            time.sleep(.025)
    QThreadPool.globalInstance().waitForDone(10000)
