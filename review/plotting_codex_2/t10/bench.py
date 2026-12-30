"""One warm-file GUI session per invocation. Synthetic and temporary inputs only."""
import logging, os, sys, tempfile, threading, time
from pathlib import Path
import numpy as np
import psutil
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QTimer, QSettings, Qt, QObject, QEvent
from matplotlib.backend_bases import MouseEvent
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.app import GrimCutWindow

logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
n,m = map(int,sys.argv[1:3])
tmp = tempfile.TemporaryDirectory()
path = Path(tmp.name)/'point.grim'
f = np.linspace(8,12,m)
# The gain alternates between 0 and +1 dB. At the correct slider step
# the entire azimuth trace must change. Image peak belongs at (0,0).
z = np.broadcast_to(10**((np.arange(m)%2)/20),(n,1,1,m)).transpose(0,1,3,2)
RcsGrid(np.linspace(-15,15,n),[0.],f,['HH'],rcs=z.astype(complex),
        units=dict(azimuth='deg',elevation='deg',frequency='GHz')).save(str(path),compressed=False)
app = QApplication([])
w = GrimCutWindow(settings=QSettings(tmp.name+'/prefs.ini',QSettings.IniFormat))
w.resize(1200,850)
w.show()
app.processEvents()
w.btn_auto_plot.setChecked(False)
proc = psutil.Process()
clock = time.perf_counter
draws,beat,mem,dialogs = [],[],[],[]
painted = []


class PaintCounter(QObject):
    def eventFilter(self, obj, event):
        if event.type()==QEvent.Paint and obj is w.plot_canvas:
            painted.append(clock())
        return False


counter = PaintCounter()
if '--auto' in sys.argv:
    w.plot_canvas.installEventFilter(counter)
timer = QTimer()
timer.setTimerType(Qt.PreciseTimer)
timer.timeout.connect(lambda:beat.append(clock()))
timer.start(10)
linked = [w.plot_canvas]
w.plot_canvas.mpl_connect('draw_event',lambda e:draws.append(clock()))


def monitor():
    while True:
        mem.append(proc.memory_info().rss/2**20)
        time.sleep(.005)


threading.Thread(target=monitor,daemon=True).start()


def events():
    app.processEvents()
    for d in app.topLevelWidgets():
        if isinstance(d,QMessageBox) and d.isVisible():
            dialogs.append(d.text())
            d.reject()


def wait(done,timeout=600):
    t = clock()
    while True:
        events()
        if done() or dialogs:
            return
        if clock()-t>timeout:
            raise TimeoutError(w.status.currentMessage()[:85])
        time.sleep(.002)


def measure(name,action,done,draw=True):
    events()
    w.status.clearMessage()
    dialogs.clear()
    draws.clear()
    beat.clear()
    if draw and w.plot_canvas is not linked[0]:
        linked[0] = w.plot_canvas
        if '--auto' in sys.argv:
            w.plot_canvas.installEventFilter(counter)
        w.plot_canvas.mpl_connect('draw_event',lambda e:draws.append(clock()))
    painted.clear()
    start_mem = proc.memory_info().rss/2**20
    mem.clear()
    start = clock()
    action()
    if name.startswith('isar_'):
        wait(lambda:not getattr(w,'_isar_busy',False))
        print('status',w.status.currentMessage()[:260].rstrip(),file=sys.stderr,flush=True)
    else:
        wait(done)
    if draw and not dialogs:
        if '--auto' in sys.argv:
            # Allow Qt and Matplotlib to flush the pending update naturally.
            # No redraw is required on a refusal.
            denied = ('failed' in w.status.currentMessage().lower()
                      or 'planning:' in w.status.currentMessage().lower()
                      or (name=='mask_finish' and w.table.rowCount()==1))
            if not denied:
                wait(lambda:len(draws)>0 and len(painted)>0,timeout=15)
        else:
            w.plot_canvas.draw()
    events()
    end = clock()
    if '--auto' in sys.argv:
        print('canvas paints',name,len(painted),file=sys.stderr,flush=True)
    peak = max([start_mem,proc.memory_info().rss/2**20]+mem)
    gap = np.diff([start]+beat+[end]).max()
    print(f'{n},{m},{name},{end-start:.4f},{gap:.4f},{start_mem:.2f},{peak:.2f},{len(draws)},{bool(dialogs)}',flush=True)
    if dialogs:
        print('dialog',dialogs[-1][:180],file=sys.stderr,flush=True)
    return not dialogs


def choose():
    w.table.selectRow(0)
    for s in (w.list_az,w.list_elev,w.list_freq,w.list_pol):
        s.selectAll()
    events()


def idle():
    return not getattr(w._plot_contexts['plotting'].session.runner,'busy',False)


def picture():
    return 'image updated' in w.status.currentMessage()


print('az,freq,action,seconds,gap_s,start_MiB,peak_MiB,draws,dialog',flush=True)
measure('drop',lambda:w._handle_files_dropped([str(path)]),lambda:w.table.rowCount()==1,False)
choose()
assert len(w._selected_indices(w.list_freq))==m
ic = w.image_analysis_controls
print('axes',ic.combo_x.currentData(),ic.combo_y.currentData(),file=sys.stderr,flush=True)
measure('waterfall',w.btn_waterfall.click,lambda:idle() and 'Waterfall updated' in w.status.currentMessage())
w.list_freq.clearSelection()
w.list_freq.item(0).setSelected(True)
w.btn_azimuth_rect.click()
wait(idle)
w.btn_slider.setChecked(True)
bar = w.plot_slider
bar.combo_axis.setCurrentIndex(bar.combo_axis.findData('frequency'))
w._refresh_plot_slider()
measure('slider',bar.btn_next.click,lambda:w._selected_indices(w.list_freq)=={1} and not bar._busy and idle())
assert np.max(abs(w.plot_ax.lines[0].get_ydata()-1))<1e-4
w.btn_slider.setChecked(False)
w.plot_control_tabs.setCurrentIndex(1)
w.btn_auto_plot.setChecked(False)
choose()
w.combo_isar_units.setCurrentText('m')
opts = w.isar_advanced
from GRIM_Backend.isar.memory import compute_memory_policy
from contextlib import nullcontext
import hashlib
opts.memory_auto.setChecked(False)
opts.memory_limit.setValue(6144)
opts.scene.setChecked('--natural' not in sys.argv)
opts.x_half.setValue(1)
opts.y_half.setValue(1)
for kind in ('isar_composite','isar_image'):
    def click():
        w._plot_controls_by_tab['isar'][kind].click()
    scope = compute_memory_policy(6144*1024**2) if '--scope' in sys.argv else nullcontext()
    with scope:
        measured = measure(kind,click,picture)
    msg = w.status.currentMessage()
    if not measured or any(k in msg.lower() for k in ('blocked','planning','failed','needs an estimated')):
        if kind=='isar_image' or '--composite-only' in sys.argv:
            sys.exit(0)
        continue
    values = w._isar_meshes[0].native_values
    print(kind,values.shape,np.nanmax(values),hashlib.sha256(values.tobytes()).hexdigest(),
          file=sys.stderr,flush=True)
    assert abs(np.nanmax(values)-.514)<.02
    if '--composite-only' in sys.argv:
        sys.exit(0)
measure('mask_open',w.btn_mask_cut.click,lambda:w._mask_cut_panel.load_button.isEnabled())
panel = w._mask_cut_panel
canvas = w.plot_canvas
for xy in [(-.4,-.4),(.4,-.4),(.4,.4),(-.4,.4),(-.4,-.4)]:
    for k in ('motion_notify_event','button_press_event','button_release_event'):
        canvas.callbacks.process(k,MouseEvent(k,canvas,*panel.ax.transData.transform(xy),
                                              button=None if k.startswith('motion') else 1))
assert panel.finish.isEnabled()
if measure('mask_finish',panel.finish.click,lambda:picture() or 'failed' in panel.message.text().lower()):
    print('cut',w.table.rowCount(),panel.message.text()[:200] if w.table.rowCount()<2 else np.nanmax(w._isar_meshes[0].native_values),file=sys.stderr)
