"""measure_random.py CHECKOUT SEED SECONDS: Measure in GRIM's window on random sweeps, sectors selected apart and samples that are missing.
Crossings, peak, width of the peak's lobe and the marker's place against my own sums over the stored samples: two samples are joined if they are neighbors in the file and both are there."""
import os, sys, time, tempfile, warnings, logging
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen'); warnings.simplefilter('ignore'); logging.getLogger('matplotlib').setLevel(logging.ERROR)
TREE = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(TREE), str(TREE/'tools/GHOST')]
import numpy as np
from PySide6.QtCore import QItemSelection, QItemSelectionModel, QSettings
from PySide6.QtWidgets import QApplication
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.app import GrimCutWindow
app = QApplication([]); tmp = tempfile.TemporaryDirectory(); W = GrimCutWindow(settings=QSettings(tmp.name+'/p.ini', QSettings.IniFormat)); W._confirm_python_script_close = lambda *_: True
W.resize(1400, 900); W.show(); rng = np.random.default_rng(int(sys.argv[2])); end = time.time()+float(sys.argv[3])
def settle(seconds=12.):
    def busy():
        timer, page = getattr(W, '_autoplot_timer', None), W.inline_analysis
        return (timer is not None and timer.isActive()) or getattr(W, '_ordinary_plot_pending', False) or (page is not None and page._analysis_runner.busy) or W._background_job_active()
    stop = time.time()+seconds
    for _ in range(3): app.processEvents()
    while busy() and time.time() < stop: app.processEvents(); time.sleep(.005)
    for _ in range(3): app.processEvents()
W.btn_auto_plot.setChecked(False)
def expected(x, y, level, drop, gap):
    """x, y with NaN where not joined -> crossings, peak, (left, right) of the lobe or None"""
    runs, now = [], []
    for i in range(len(x)):
        if now and (not np.isfinite(y[i]) or not np.isfinite(x[i]) or (gap and x[i]-x[now[-1]] > gap)): runs.append(now); now = []
        if np.isfinite(y[i]) and np.isfinite(x[i]): now.append(i)
    if now: runs.append(now)
    def cross(run, at):
        out = []
        for a, b in zip(run, run[1:]):
            p, q = y[a]-at, y[b]-at
            if p == 0: out.append(x[a])
            elif p*q < 0: out.append(x[a]+(x[b]-x[a])*p/(p-q))
        if run and y[run[-1]] == at: out.append(x[run[-1]])
        return out
    top = np.nanargmax(np.where(np.isfinite(x), y, np.nan)); lobe = None
    for run in runs:
        if top in run:
            c = np.array(cross(run, y[top]-drop)); l, r = c[c < x[top]], c[c > x[top]]
            if len(l) and len(r): lobe = (l[-1], r[0])
    return sorted(set(c for run in runs for c in cross(run, level))), (x[top], y[top]), lobe
count, wrong, seen = 0, [], {}
while time.time() < end:
    axis = rng.choice(['azimuth', 'azimuth', 'frequency', 'elevation']); big = axis == 'azimuth' and rng.random() < .2
    n = int(rng.integers(21000, 26000)) if big else int(rng.integers(31, 400)); step = 360/n if big else rng.choice([.25, .5, 1.])
    start = {'azimuth': rng.choice([-180., 0., -60., 20.]), 'frequency': 100., 'elevation': -60.}[axis]
    if axis == 'azimuth' and not big: n = min(n, int(359/step))
    if axis == 'elevation': n = min(n, int(120/step))
    x = np.round(start+step*np.arange(n), 9); level = -20+np.cumsum(rng.normal(0, 1, n))*rng.choice([.3, 1.]) if not big else -20+8*np.sin(np.arange(n)/rng.uniform(40, 900))+4*np.sin(np.arange(n)/rng.uniform(700, 5000)); level -= max(0, level.max()-30)
    lost = np.zeros(n, bool)
    for _ in range(int(rng.integers(0, 4))): a = int(rng.integers(0, n)); lost[a:a+int(rng.integers(1, max(2, n//8)))] = True
    keep = np.ones(n, bool)
    if rng.random() < .7:
        keep[:] = False
        for _ in range(int(rng.integers(1, 4))): a = int(rng.integers(0, n-5)); keep[a:a+int(rng.integers(5, max(6, n//2)))] = True
    if (keep & ~lost).sum() < 6: continue
    field = np.where(lost, np.nan, 10**(level/20))*np.exp(1j*rng.uniform(0, 6)); axes = dict(azimuth=[0., 1.], elevation=[0., 1.], frequency=[9., 10.]); axes[axis] = x; place = ('azimuth', 'elevation', 'frequency').index(axis); shape = [1, 1, 1, 1]; shape[place] = n; full = [2, 2, 2, 1]; full[place] = n
    samples = np.ones(full, np.complex64); where = [slice(0, 1)]*3; where[place] = slice(None); samples[tuple(where)] = field.reshape(shape)      # the second look, cut and frequency are complete, so that every value stands in GRIM's lists
    grid = RcsGrid(axes['azimuth'], axes['elevation'], axes['frequency'], ['HH'], samples, units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'), extra=dict(time_convention='exp(+jwt)'))
    W._add_dataset_row(grid, f'S{count}', 'made', dirty=False); W.table.clearSelection(); W.table.selectionModel().select(W.table.model().index(W.table.rowCount()-1, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows); settle()
    for name, box in (('azimuth', W.list_az), ('elevation', W.list_elev), ('frequency', W.list_freq)):
        box.clearSelection(); model = box.selectionModel()
        if name != axis: box.item(0).setSelected(True); continue
        assert box.count() == n, (axis, box.count(), n)
        edge = np.flatnonzero(np.diff(np.r_[0, keep.astype(int), 0])); chosen = QItemSelection()
        for a, b in zip(edge[::2], edge[1::2]): chosen.select(box.model().index(int(a), 0), box.model().index(int(b-1), 0))
        model.select(chosen, QItemSelectionModel.ClearAndSelect); mine = box
    settle(); picked = np.zeros(n, bool); picked[[i.row() for i in mine.selectedIndexes()]] = True; assert (picked == keep).all(), (picked.sum(), keep.sum()); how = dict(azimuth=rng.choice(['azimuth_rect', 'azimuth_polar']), elevation='elevation_sweep', frequency='frequency')[axis]
    W._plot_controls_by_tab['plotting'][how].click(); settle(20); W._plot_controls_by_tab['plotting']['measure'].click(); settle(); p = W.inline_analysis
    native = bool(rng.random() < .5); p.trace_combo.setCurrentIndex(0 if native else 1)
    if (p.trace_combo.currentData() is None) != native: wrong.append(f'{how}: no such source'); p.deactivate(); continue
    at, drop, gap = round(float(rng.uniform(np.percentile(level[keep & ~lost], 10), np.percentile(level[keep & ~lost], 90))), 3), float(rng.choice([1., 3., 10.])), None
    if rng.random() < .3: gap = round(float(step*rng.choice([1.5, 3.5])), 3)
    p.use_region.setChecked(False); p.crossing_level.setValue(at); p.peak_drop.setValue(drop); p.gap.setValue(gap or 1.); p.gap_enabled.setChecked(gap is not None)
    p._mark_measurement('peak'); settle(); name = f'{how}, {n} samples, {"native cut" if native else "drawn curve"}{", gaps split" if gap else ""}, {len(np.flatnonzero(np.diff(np.r_[0, keep.astype(int), 0])))//2} sectors, {int(lost[keep].sum())} missing'
    count += 1; seen[how, native] = seen.get((how, native), 0)+1
    if p._measurement is None: wrong.append(f'{name}: nothing measured: {p.summary.text()[:120]}'); p.deactivate(); continue
    result = p._measurement[2]; rows = np.flatnonzero(keep); cut = np.flatnonzero(np.diff(rows) != 1)+1
    a = np.insert(x[rows], cut, np.nan); b = np.insert(np.where(lost, np.nan, 20*np.log10(abs(np.nan_to_num(field.astype(np.complex64), nan=1.))))[rows], cut, np.nan)
    crossings, peak, lobe = expected(a, b, at, drop, gap); got = sorted(result['crossings']); width = result['bandwidth']
    if len(got) != len(crossings) or (len(got) and max(abs(np.subtract(got, crossings))) > 2e-3*step+1e-6): wrong.append(f'{name}: {len(got)} crossings, should be {len(crossings)}')
    elif abs(result['peak']['x']-peak[0]) > 1e-6 or abs(result['peak']['y']-peak[1]) > 1e-3: wrong.append(f"{name}: peak {result['peak']}, should be {peak}")
    elif (width is None) != (lobe is None) or (lobe and max(abs(width['left']-lobe[0]), abs(width['right']-lobe[1])) > 2e-3*step+1e-6): wrong.append(f'{name}: width {width}, should be {lobe}')
    else:
        marks = W._plot_marker_list(); mx, my = W._marker_point(marks[-1]) if marks else (np.nan, np.nan)
        if marks and marks[-1]['line'].axes.name == 'polar': mx = np.rad2deg(mx)
        if not (abs(mx-peak[0]) < 1e-4 and abs(my-peak[1]) < 1e-3): wrong.append(f'{name}: marker at {mx:.4f}, {my:.3f}, should be {peak}')
    if os.environ.get('SHOW') and wrong and wrong[-1].startswith(name):
        m = p._measurement; span = lambda v: (len(v), *( (float(np.nanmin(v)), float(np.nanmax(v))) if np.isfinite(v).any() else ('none',)))
        print(wrong[-1], '\n      source', p.dataset_combo.currentText(), p.axis_combo.currentText(), {k: c.currentText() for k, c in p.fixed.items()}, 'level', at, p.crossing_level.value(), 'drop', drop, p.peak_drop.value(), 'gap', gap, 'region', p._region(), 'x', span(m[0]), 'y', span(m[1]), 'mine', span(a), span(b), p.summary.text()[:120], W.status.currentMessage()[:160], flush=True)
    W._clear_plot_markers(); p.gap_enabled.setChecked(False); p.deactivate()
print(f'{TREE.name}: {count} measurements {({str(k): v for k, v in seen.items()})}; {len(wrong)} wrong')
for line in wrong[:14]: print('   ', line)
sys.stdout.flush(); os._exit(0)
