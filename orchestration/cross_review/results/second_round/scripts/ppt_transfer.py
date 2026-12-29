"""Random selections in Plotting, then "Use current Plotting setup" in PPT: the slides must draw what Plotting draws, or PPT must refuse and say why.
ppt_transfer.py OUT SEED SECONDS"""
from win import *
import random, time
from GRIM_Backend.datasets.grid import RcsGrid as _Grid
units = {'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz', 'rcs_log_unit': 'dBsm', 'rcs_linear_quantity': 'sigma_3d'}
rng = random.Random(int(sys.argv[2])); end = time.time() + float(sys.argv[3]); nr = np.random.default_rng(int(sys.argv[2]))
AXES = {'circle': np.arange(0., 360., 10.), 'signed': np.arange(-180., 180., 10.), 'sector': np.arange(20., 141., 5.), 'uneven': np.r_[np.arange(0., 60., 5.), np.arange(60., 181., 12.)], 'closed': np.arange(0., 361., 15.)}
EL, F = np.arange(-10., 31., 5.), np.round(np.arange(8., 12.1, .5), 6)
for n, az in AXES.items():
    v = 10 ** (nr.uniform(-40, 10, (len(az), len(EL), len(F), 2)) / 20) * np.exp(2j * np.pi * nr.random((len(az), len(EL), len(F), 2)))
    if n == 'closed': v[-1] = v[0]
    if n == 'uneven': v[nr.random(v.shape) < .15] = np.nan
    _Grid(az, EL, F, ['VV', 'HH'], v, units=units).save(str(FILES / f'{n}.grim'))
load(*[FILES / f'{n}.grim' for n in AXES]); tab = W.main_tabs; where = [tab.tabText(k) for k in range(tab.count())].index('PPT'); row = {n: k for k, n in enumerate(AXES)}
def plots(thing, depth=0):
    if hasattr(thing, 'series') and hasattr(thing, 'x_limits'): yield thing; return
    if isinstance(thing, (tuple, list)):
        for part in thing: yield from plots(part, depth + 1)
    elif depth < 6 and hasattr(thing, '__dataclass_fields__'):
        for name in thing.__dataclass_fields__: yield from plots(getattr(thing, name), depth + 1)
def curve(x, y, turn=False):
    """The samples that are drawn, sorted; the angle of a polar plot in degrees."""
    x, y = np.asarray(x, float), np.asarray(y, float); ok = np.isfinite(x) & np.isfinite(y); x, y = x[ok], y[ok]
    if turn: x = np.round(np.degrees(x) % 360, 6) % 360; k = np.unique(x, return_index=True)[1]; x, y = x[k], y[k]
    k = np.argsort(x, kind='stable'); return x[k], y[k]
seen = {'same': 0, 'refused': 0, 'other': 0}; why = {}; n = 0
while time.time() < end:
    n += 1; name = rng.choice(list(AXES)); az = AXES[name]; mode = rng.choice(['azimuth_rect', 'azimuth_rect', 'azimuth_polar', 'elevation', 'frequency']); kind = rng.choice(['all', 'sector', 'one left out', 'some', 'every second'])
    axis = az if 'azimuth' in mode else EL if mode == 'elevation' else F; k = list(range(len(axis)))
    if kind == 'sector': a, b = sorted(rng.sample(k, 2)); k = k[a:b + 1]
    if kind == 'one left out': k.remove(rng.choice(k[1:-1]))
    if kind == 'some': k = sorted(rng.sample(k, rng.randint(2, len(k) - 1)))
    if kind == 'every second': k = k[::2]
    chosen = [float(axis[i]) for i in k]; pol = rng.choice(['VV', 'HH']); one = lambda values: [float(rng.choice(list(values)))]
    what = dict(az=chosen, el=one(EL), f=one(F)) if 'azimuth' in mode else dict(az=one(az), el=chosen, f=one(F)) if mode == 'elevation' else dict(az=one(az), el=one(EL), f=chosen)
    if tab.currentIndex() != 0: tab.setCurrentIndex(0); p.pump()
    pick(row[name], pols=[pol], **what); button = {'azimuth_rect': W.btn_azimuth_rect, 'azimuth_polar': W.btn_azimuth_polar, 'frequency': W.btn_frequency, 'elevation': W._plot_controls_by_tab['plotting']['elevation_sweep']}[mode]
    button.click(); wait(); polar = mode == 'azimuth_polar'; lines = [curve(l.get_xdata(), l.get_ydata(), polar) for l in W.plot_ax.lines if len(l.get_xdata()) and not str(l.get_label()).startswith('_cursor')]; lines = [l for l in lines if len(l[0])]
    tab.setCurrentIndex(where); p.pump(); ppt = W.ppt_workspace; before = len(p.dialogs); ppt._use_current_plot_setup(); p.pump(); told = ppt.status_label.text() + ' '.join(str(d) for d in p.dialogs[before:])
    if 'come back' in told or 'Select all' in told or 'left out' in told or 'sweep the full' in told: seen['refused'] += 1; key = (mode, kind, 'refused'); why[key] = why.get(key, 0) + 1; continue
    built = ppt.build_preview(); p.pump(); wait(); slides = []
    for plot in plots(ppt._preview_plan) if built else ():
        for s in plot.series:
            x, y = curve(s.x, s.y); lo, hi = plot.x_limits if plot.x_limits and not polar else (-np.inf, np.inf); inside = (x >= min(lo, hi) - 1e-6) & (x <= max(lo, hi) + 1e-6); slides.append((x[inside], y[inside]))     # what the slide shows
    if polar: slides = [curve(np.radians(x), y, True) for x, y in slides]
    slides = [s for s in slides if len(s[0])]; same = len(lines) == len(slides) and all(len(a[0]) == len(b[0]) and np.allclose(a[0], b[0], atol=1e-6) and np.allclose(a[1], b[1], atol=.02) for a, b in zip(lines, slides))
    seen['same' if same else 'other'] += 1; key = (mode, kind, 'same' if same else 'OTHER'); why[key] = why.get(key, 0) + 1
    if not same and why[key] <= 2: print('OTHER', name, mode, kind, 'chosen', [f'{v:g}' for v in chosen][:12], '...', len(chosen), '| Plotting', [len(l[0]) for l in lines], 'slides', [len(s[0]) for s in slides], '| says:', told[-160:].replace('\n', ' '), flush=True)
print(n, 'selections:', seen); [print('  ', *k, v) for k, v in sorted(why.items())]
done()
