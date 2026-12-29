"""Random user actions with Hold in the analysis views; after each one every curve is compared with the numbers its label names."""
import sys
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1; steps = int(sys.argv[4]) if len(sys.argv) > 4 else 60
from isar_gui import *
import re, collections
from GRIM_Backend.datasets.grid import RcsGrid
rng = np.random.default_rng(seed)
D = {}
def mk(name, az, el, f, pols, funit='GHz', q='sigma_3d'):
    V = (rng.normal(size=(len(az), len(el), len(f), len(pols))) + 1j*rng.normal(size=(len(az), len(el), len(f), len(pols))))*10**rng.uniform(-1, .5)
    # smooth in frequency and azimuth so that unwrapping is defined
    g = RcsGrid(np.asarray(az, float), np.asarray(el, float), np.asarray(f, float), list(pols), rcs=V.copy(),
                units=dict(azimuth='deg', elevation='deg', frequency=funit, rcs_linear_quantity=q, rcs_log_unit='dBsm'))
    D[name] = (g, V); return add(name, g)
F = np.arange(8, 12.01, .5)
mk('alpha run', np.arange(0, 360, 10.), [0., 10.], F, ['VV', 'HH', 'VH', 'HV'])
mk('beta run', np.arange(-180, 180, 10.), [0., 10.], F, ['HH', 'VV'])
mk('gamma run', np.arange(0, 360, 20.), [0., 5.], F*1000, ['VV', 'HV', 'VH'], 'MHz')
mk('delta run', np.arange(0, 91, 10.), [0., 10.], np.arange(8, 12.01, 1.), ['VV', 'HH'])
window.table.setCurrentCell(0, 0); rows(0)
window._show_engineering_tool('phase'); p.pump()
A = window.inline_analysis
print('views', [A.phase_view.itemData(i) for i in range(A.phase_view.count())], [A.pol_view.itemData(i) for i in range(A.pol_view.count())])
hold = window.btn_hold
UNIT = dict(GHz=1., MHz=1e-3, deg=1.)
def parse(label):
    name, pol, rest = label.rsplit(' | ', 2)
    fixed = {k: (float(v), u) for k, v, u in re.findall(r'(\w+)=([-\d.e+]+) (\w+)', rest)}
    return name, pol, fixed
def lookup(name, pol, fixed, axis, x, xunit):
    """field of a dataset at the places x along the axis, or nan"""
    g, V = D[name]
    fscale = UNIT[g.units['frequency']]
    axes = dict(azimuth=np.asarray(g.azimuths) % 360, elevation=np.asarray(g.elevations), frequency=np.asarray(g.frequencies)*fscale)
    l = list(g.polarizations).index(pol)
    def at(ax, v):
        v = v % 360 if ax == 'azimuth' else v
        i = np.flatnonzero(np.abs(axes[ax] - v) < 1e-5)
        return int(i[0]) if len(i) else None
    fx = {k: at(k, v*UNIT[u]) for k, (v, u) in fixed.items()}
    if any(v is None for v in fx.values()): return np.full(len(x), np.nan + 0j), 'a fixed place that the dataset does not have'
    out = []
    for v in np.asarray(x)*UNIT[xunit]:
        if not np.isfinite(v): out.append(np.nan); continue
        i = dict(fx); i[axis] = at(axis, v)
        out.append(np.nan if i[axis] is None else V[i['azimuth'], i['elevation'], i['frequency'], l])
    return np.array(out, complex), ''
bad = []; seen = collections.Counter()
def note(step, what): bad.append((step, what)); print('***', step, what, flush=True)
def check(step, did):
    fig = window.plot_figure
    mode = window.last_plot_mode
    if not str(mode).startswith('engineering'): return
    key = mode.split('_', 1)[1]; view = A.phase_view.currentData() if key == 'phase' else A.pol_view.currentData()
    if key == 'phase' and str(view).startswith('iq'):
        held = getattr(fig, '_grim_iq_held', None)
        c = A._iq_controller
        if c is None: return
        for item in c.series if view in ('iq', 'iq_compare') else []:
            name, pol, fixed = parse(item['label'])
            if name not in D: continue
            want, why = lookup(name, pol, fixed, item['axis'], item['x'], item['x_unit'])
            got = item['native_field']
            e = np.nanmax(abs(got - want)) if np.isfinite(want).any() else np.inf
            seen['iq'] += 1
            if not e < 1e-6: note(step, f'I/Q {item["label"]}: {why} error {e} after {did}')
        leg = fig.axes[0].get_legend()
        if leg is not None:
            t = [x.get_text().replace('\n', ' ') for x in leg.get_texts()]
            dup = [k for k, n in collections.Counter(t).items() if n > 1]
            if dup: note(step, f'I/Q legend says the same twice: {dup} of {[i["label"] for i in c.series]} after {did}')
        return
    for number, ax in enumerate(fig.axes):
        lines = [l for l in ax.lines if hasattr(l, '_grim_cut')]
        xl = next((a.get_xlabel() for a in reversed(fig.axes) if a.get_xlabel()), '')
        m = re.match(r'(\w+) \((\w+)\)', xl)
        if m is None: note(step, f'no axis label: {[a.get_xlabel() for a in fig.axes]} lines {len(lines)} status {status()[:150]} summary {A.summary.text()[:200]} after {did}') if lines else None; continue
        axis, unit = m[1].lower(), m[2]
        texts = {}
        for l in lines:
            label, part, sub = l._grim_cut
            name, *rest = label.rsplit(' | ', 2)
            nat = getattr(l, '_grim_native_samples', None)
            x, y = np.asarray(l.get_xdata(), float), np.asarray(l.get_ydata(), float)
            fx = {k: (float(v), u) for k, v, u in re.findall(r'(\w+)=([-\d.e+]+) (\w+)', rest[-1] if rest else '')}
            if name not in D: note(step, f'curve of an unknown dataset {label}'); continue
            deg = lambda f: np.degrees(np.angle(f))
            wrap = lambda d: (d + 180) % 360 - 180
            if key == 'phase':
                pol = rest[0]
                want, why = lookup(name, pol, fx, axis, x, unit)
                if sub is not None:
                    other, why2 = lookup(sub, pol, fx, axis, x, unit); why = why or why2
                    e = wrap(y - deg(want*np.conj(other)))
                elif part in ('dBsm',): e = y - 20*np.log10(abs(want))
                elif part in ('Wrapped', 'Locally unwrapped', 'Local unwrapped phase'): e = wrap(y - deg(want))
                else: continue
            else:
                part = str(part)
                if ' / ' in part or ' − ' in part:
                    a, b = re.split(r' / | − ', part); a1, w1 = lookup(name, a, fx, axis, x, unit); b1, w2 = lookup(name, b, fx, axis, x, unit); why = w1 or w2
                    e = y - 20*np.log10(abs(a1/b1)) if ' / ' in part else wrap(y - deg(a1*np.conj(b1)))
                elif part in ('VV', 'HH', 'VH', 'HV'):
                    want, why = lookup(name, part, fx, axis, x, unit); e = y - 20*np.log10(abs(want))
                else: continue
            seen[f'{key} {view} {part if key == "phase" else ""}'] += 1
            ok = np.isfinite(y)
            worst = np.max(abs(e[ok])) if ok.any() and np.isfinite(e[ok]).all() else (np.nan if ok.any() else 0)
            if not worst < 1e-3: note(step, f'{key}/{view} panel {number}: curve "{label}" part {part} minus {sub}: {why} error {worst} deg or dB after {did}')
        leg = ax.get_legend()
        if leg is not None and leg.get_visible():
            t = [(x.get_text().replace('\n', ' ')) for x in leg.get_texts()]
            dup = [k for k, n in collections.Counter(t).items() if n > 1]
            if dup: note(step, f'legend of panel {number} says the same twice: {dup}; cuts {[l._grim_cut for l in lines]}, title {ax.get_title()!r} after {did}')
            hc = [h.get_color() if hasattr(h, 'get_color') else None for h in leg.legend_handles]
            real = [l for l in lines if l.get_label() and not l.get_label().startswith('_')]
            if len(real) == len(hc):
                from matplotlib.colors import to_hex
                if [to_hex(h) for h in hc] != [to_hex(l.get_color()) for l in real]: note(step, f'legend colors differ from the curves in panel {number} after {did}')
def curve_count(): return [len([l for l in a.lines if hasattr(l, '_grim_cut')]) for a in window.plot_figure.axes]
def names(): return [window.table.item(r, 0).text() for r in range(window.table.rowCount())]
def act(step):
    kinds = ['rows', 'rows', 'pol', 'az', 'el', 'f', 'view', 'axis', 'hold', 'slider', 'slider', 'slideraxis', 'update', 'update', 'B', 'optA', 'delete', 'undo', 'tool', 'auto']
    w_ = np.array([2, 2, 2, 2, 1.5, 2, .6, .3, .15, 3, 3, .8, 3, 3, 1.5, 1, .35, .8, .25, .2]); k = rng.choice(kinds, p=w_/w_.sum())
    n = window.table.rowCount()
    if k == 'rows':
        w = list(rng.permutation(n)[:rng.integers(1, min(n, 3) + 1)]); rows(*map(int, w)); return f'select {[names()[i] for i in w]}'
    if k in ('pol', 'az', 'el', 'f'):
        l = dict(pol=window.list_pol, az=window.list_az, el=window.list_elev, f=window.list_freq)[k]
        if not l.count(): return 'none'
        if k in ('az', 'f') and rng.random() < .4: sel(l, None); return f'{k} all'
        i = int(rng.integers(l.count())); sel(l, [i]); return f'{k} {l.item(i).text()}'
    if k == 'view':
        c = A.phase_view if A.active_key == 'phase' else A.pol_view
        i = int(rng.integers(c.count())); c.setCurrentIndex(i); p.pump(); return f'view {c.itemData(i)}'
    if k == 'axis': i = int(rng.integers(3)); A.axis_combo.setCurrentIndex(i); p.pump(); return f'cut axis {A.axis_combo.currentData()}'
    if k == 'hold': hold.click(); p.pump(); return f'hold {hold.isChecked()}'
    if k == 'slideraxis':
        c = window.plot_slider.combo_axis; i = int(rng.integers(c.count())); c.setCurrentIndex(i); p.pump(); return f'slider axis {c.currentData()}'
    if k == 'slider':
        if not window.btn_slider.isChecked(): window.btn_slider.click(); p.pump()
        bar = window.plot_slider; m = bar.slider.maximum()
        if m < 1: return 'slider has no positions'
        v = int(rng.integers(m + 1)); bar.slider.setValue(v); p.pump(); time.sleep(.09); p.pump(); return f'slider {bar.axis()} to {bar.value_label.text()}'
    if k == 'update': A.refresh_button.click(); p.pump(); return 'Update'
    if k == 'B' and A.reference_combo.count() > 1: i = int(rng.integers(A.reference_combo.count())); A.reference_combo.setCurrentIndex(i); p.pump(); return f'B = {A.reference_combo.currentText()}'
    if k == 'optA' and A.dataset_combo.count() > 1: i = int(rng.integers(A.dataset_combo.count())); A.dataset_combo.setCurrentIndex(i); p.pump(); return f'A = {A.dataset_combo.currentText()}'
    if k == 'delete' and n > 2:
        r = int(rng.integers(n)); name = names()[r]; rows(r); window._delete_selected_datasets(); p.pump(); return f'delete {name}'
    if k == 'undo': window._undo_last_deleted_datasets(); p.pump(); return 'undo delete'
    if k == 'tool': t = str(rng.choice(['phase', 'phase', 'polarization'])); window._show_engineering_tool(t); p.pump(); return f'tool {t}'
    if k == 'auto': window.btn_auto_scale.click() if hasattr(window, 'btn_auto_scale') else None; p.pump(); return 'auto scale'
    return 'nothing'
log = []
most = 0
hold.click(); p.pump(); print('hold', hold.isChecked())
if len(sys.argv) > 5:
    if sys.argv[5] in ('ratios', 'reciprocity', 'pphase'):
        window._show_engineering_tool('polarization'); p.pump(); A.pol_view.setCurrentIndex(A.pol_view.findData(sys.argv[5].replace('pphase', 'phase')))
    else: A.phase_view.setCurrentIndex(A.phase_view.findData(sys.argv[5]))
    p.pump()
for step in range(steps):
    did = act(step); log.append(did); most = max([most, *curve_count()] or [0])
    if os.environ.get('SHOW'): print(step, did, '|', window.last_plot_mode, curve_count(), status()[:100])
    window.plot_canvas.draw(); p.pump(); check(step, did + ' (before: ' + '; '.join(log[-4:-1]) + ')')
    if window.table.rowCount() < 2: break
print('seed', seed, 'steps', step + 1, 'compared', dict(seen), 'most curves in a panel', most, 'wrong', len(bad), 'problems', p.problems[:3])
p.problems.clear(); p.finish()
