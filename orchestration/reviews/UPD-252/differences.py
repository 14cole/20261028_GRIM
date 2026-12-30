"""GHOST 2-D, UPD-252: a panel with a small feature less the same panel without it, solved as the window does by default now (Fixed, not checked, P3, local sizing) and with Automatic, against finer meshes (cubic, local sizing at twice the density or more; "fine meshes" = how far cubic meshes with global sizing at 1.3 to 2 times the density are from them).
differences.py CHECKOUT cases CASE GHZ [CASE GHZ ...]      CASE as in seam_in_panel.py (A to F are Codex's panels)
differences.py CHECKOUT random SEED SECONDS [large]        random panels of UPD-242/gap_less_skin.py
Also with the plain panel drawn as one line, without the points at the ends of the feature. Errors in dB at looks 5 (cases) or 10 degrees (random) apart within 20 dB of the difference's peak."""
import os, sys, time, warnings, pathlib; warnings.simplefilter('ignore'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; WHAT = sys.argv[2]; ARGS = sys.argv[3:]; seam = HERE.parents[1]/'cross_review/results/codex_second_round/scripts/seam_in_panel.py'
exec(seam.read_text().split('db = lambda v')[0].replace('os.path.abspath(__file__)', 'str(seam)'))
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
LARGE = 'large' in ARGS; exec('def snap2'+(HERE.parent/'UPD-242/gap_less_skin.py').read_text().split('\ndef snap')[1].split('\nOPTIONS')[0].replace('snap(', 'snap2('))
db = lambda v: 20*np.log10(np.maximum(np.abs(v), 1e-300)); size = {}
def usual(s, ghz, looks, sizing='local', order=3, factor=1., who=None):
    r = solve_monostatic_rcs_2d(scale_snapshot_panel_density(s, factor) if factor != 1 else s, [ghz], looks, geometry_units='meters', execution_options=dict(automatic_options(), basis_order=order, mesh_strategy=sizing, **OPTIONS)); size[who] = r['metadata']['panel_count']; return field(r)
def auto(s, ghz, looks): r = solve_monostatic_rcs_2d_certified(s, [ghz], looks, geometry_units='meters', execution_options=dict(automatic_options(), **OPTIONS)); size['auto'] = f"{r['metadata'].get('polynomial_degree', 1)}:{r['metadata']['panel_count']}"; return field(r)
def bare(s):
    """The plain panel without points inside a straight side."""
    import copy; s = copy.deepcopy(s)
    for segment in s['segments']:
        points = [(float(q['x1']), float(q['y1'])) for q in segment['point_pairs']]+[(float(segment['point_pairs'][-1]['x2']), float(segment['point_pairs'][-1]['y2']))]; closed = np.hypot(*np.subtract(points[0], points[-1])) < 1e-9; p = np.array(points[:-1] if closed else points); keep = []
        for i in range(len(p)):
            before, after = p[i]-p[i-1], p[(i+1) % len(p)]-p[i]; straight = abs(before[0]*after[1]-before[1]*after[0]) < 1e-9*np.hypot(*before)*np.hypot(*after)+1e-15 and before@after > 0
            if not straight or (not closed and i in (0, len(p)-1)): keep.append(p[i])
        keep = np.array(keep+[keep[0]] if closed else keep); one = segment['point_pairs'][0]; segment['point_pairs'] = [dict(one, x1=float(a[0]), y1=float(a[1]), x2=float(b[0]), y2=float(b[1])) for a, b in zip(keep, keep[1:])]
    return s
def compare(there, plain, ghz, looks, factor, other):
    t = {}; got = {}; simple = bare(plain)
    for name, run in (('Automatic', lambda: auto(there, ghz, looks)-auto(plain, ghz, looks)), ('fixed', lambda: usual(there, ghz, looks, who='with')-usual(plain, ghz, looks, who='without')), ('fixed, one line', lambda: usual(there, ghz, looks)-usual(simple, ghz, looks)), ('global', lambda: usual(there, ghz, looks, 'global')-usual(plain, ghz, looks, 'global'))):
        start = time.time()
        try: got[name] = run()
        except Exception as exc: print(f'      {name}: {type(exc).__name__}: {str(exc)[:200]}')
        t[name] = time.time()-start
    fine = lambda s, sizing, factor: usual(s, ghz, looks, sizing, 3, factor); ref = fine(there, 'local', factor)-fine(plain, 'local', factor); sure = fine(there, 'global', other)-fine(plain, 'global', other); body = db(usual(plain, ghz, looks)).max(1); out = {}
    for p, pol in ((0, 'VV'), (1, 'HH')):
        x = db(ref[p]); near = x > x.max()-20; out[pol] = dict(below=body[p]-x.max(), sure=abs(db(sure[p])-x)[near].max(), **{name: abs(db(v[p])-x)[near].max() for name, v in got.items()})
    return out, t
if WHAT == 'cases':
    for case, ghz in zip(ARGS[::2], map(float, ARGS[1::2])):
        there, plain = drawn(case); out, t = compare(there, plain, ghz, LOOKS, 2., 1.7)
        print(f"{case} {ghz:g} GHz, panels {size['with']} and {size['without']} (Automatic {size['auto']}), {t['Automatic']:.0f} s Automatic, {t['fixed']:.0f} s fixed", flush=True)
        for pol, o in out.items(): print(f"   {pol}: {o['below']:.0f} dB below the panel; at most off: "+', '.join(f'{name} {o[name]:.2f}' for name in ('Automatic', 'fixed', 'fixed, one line', 'global') if name in o)+f" dB (fine meshes {o['sure']:.2f})", flush=True)
else:
    seed, limit = int(ARGS[0]), float(ARGS[1]); looks = [float(v) for v in np.linspace(15, 165, 16)]; rows = []; begun = time.time(); k = 0
    while time.time()-begun < limit:
        rng = np.random.default_rng([seed, k]); k += 1; name, there, plain = panel(rng); ghz = float(rng.choice([6., 10., 14.] if LARGE else [1., 2., 3., 6., 10.]))
        try: out, t = compare(there, plain, ghz, looks, 1.6 if LARGE else 2.5, 1.3 if LARGE else 2.)
        except Exception as exc: print(f'{k-1:4d} {name}, {ghz:g} GHz: {type(exc).__name__}: {str(exc)[:150]}'); continue
        row = [max(o.get(w, np.nan) for o in out.values()) for w in ('Automatic', 'fixed', 'fixed, one line', 'global')]+[max(o['sure'] for o in out.values()), t['Automatic'], t['fixed'], max(o['below'] for o in out.values())]; rows.append(row)
        if max(row[1:3]) > .3 or row[0] > 1: print(f"{k-1:4d} {name}, {ghz:g} GHz, {row[7]:.0f} dB below the panel: Automatic {row[0]:.2f}, fixed {row[1]:.2f}, fixed with one line {row[2]:.2f}, global {row[3]:.2f} dB off (fine meshes {row[4]:.2f})", flush=True)
    v = np.array(rows); ok = v[:, 4] < .1; w = v[ok]
    print(f"=== {sys.argv[1].rstrip('/').rsplit('/', 1)[-1]}, seed {seed}{' large' if LARGE else ''}: {len(v)} panels, {(~ok).sum()} left out (their fine meshes differ by more than 0.1 dB); largest error, median / 90% / worst: "+'; '.join(f'{name} {np.nanmedian(w[:, i]):.2f} / {np.nanquantile(w[:, i], .9):.2f} / {np.nanmax(w[:, i]):.2f} dB' for i, name in enumerate(('Automatic', 'fixed', 'fixed with one line', 'global')))+f"; time {w[:, 5].sum():.0f} and {w[:, 6].sum():.0f} s")
