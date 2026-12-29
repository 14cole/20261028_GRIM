"""shown_places.py CHECKOUT SEED SECONDS OUT.npz: one target in a random sweep, at a random place that every look supports by its own steps. Does the image show it, at its level, and what false return is left at the places that GRIM shows?
Sweeps: even, two or three steps, uneven, missing looks, two sectors or bands with a gap; ISAR and Composite with every method, the sector at any azimuth, an entered center, both flips, body frame.
shown_places.py compare OLD.npz NEW.npz"""
import sys, time, warnings; warnings.simplefilter('ignore')
import numpy as np
WAYS = [(m, w) for m in ('coherent', 'composite') for w in ('auto', 'accurate', 'fast')]
if sys.argv[1] == 'compare':
    a, b = (np.load(p, allow_pickle=True)['rows'] for p in sys.argv[2:4]); a, b = ({tuple(r[0]): r for r in t} for t in (a, b)); both = sorted(set(a) & set(b)); kind = lambda k: a[k][5].split(' |')[0]
    print(len(both), 'images in both'); q = lambda v, *p: ' '.join(f'{x:6.1f}' for x in np.percentile(v, p))
    for mode, way in WAYS:
        for even in (True, False):
            ks = [k for k in both if WAYS[k[1]] == (mode, way) and (kind(k) == 'even') == even]
            if not ks: continue
            t = [[(r[k][1], r[k][2], r[k][3], r[k][4]) for k in ks] for r in (a, b)]; t = [np.array(x, float) for x in t]; o, n = t
            print(f"{mode:9s} {way:8s} {'even steps ' if even else 'other steps'} {len(ks):4d}: target shown {np.isfinite(o[:, 0]).mean():6.1%} -> {np.isfinite(n[:, 0]).mean():6.1%}; level, worst {np.nanmax(abs(o[:, 0])):5.2f} -> {np.nanmax(abs(n[:, 0])):5.2f} dB; "
                  f"false returns shown, 50th 90th 99th percentile and worst {q(o[:, 1], 50, 90, 99, 100)} -> {q(n[:, 1], 50, 90, 99, 100)} dB, above -12 dB {(o[:, 1] > -12).sum()} -> {(n[:, 1] > -12).sum()}; shown part of the supported area, median and least {np.median(o[:, 2]):.2f} {o[:, 2].min():.2f} -> {np.median(n[:, 2]):.2f} {n[:, 2].min():.2f}; of the plot {np.median(o[:, 3]):.0%} -> {np.median(n[:, 3]):.0%}")
    bad = sorted(both, key=lambda k: -b[k][2])[:6]; print('strongest false returns now:'); [print(f'  {a[k][2]:.1f} -> {b[k][2]:.1f} dB, {WAYS[k[1]]}, {b[k][5][:300]}') for k in bad]
    lost = [k for k in both if np.isfinite(a[k][1]) and not np.isfinite(b[k][1])]; print(len(lost), 'targets no longer shown:'); [print(f'  {WAYS[k[1]]}, {b[k][5][:300]}') for k in lost[:6]]
    off = sorted((k for k in both if np.isfinite(b[k][1])), key=lambda k: -abs(b[k][1]))[:4]; print('levels farthest off now:'); [print(f'  {a[k][1]:.2f} -> {b[k][1]:.2f} dB, {WAYS[k[1]]}, {b[k][5][:300]}') for k in off]; sys.exit()
tree, seed, seconds, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.isar.geometry import blank_unsupported
from GRIM_Backend.plotting.modes.isar_mode import form_isar
C = 299_792_458.; end = time.time()+seconds; rows = []; number = 0
def axis(r, step, looks, kind):
    """positions, and the step that counts at each of them"""
    if kind == 'even': d = np.full(looks, step)
    elif kind == 'steps': d = np.concatenate([np.full(max(5, looks//3), step/v) for v in r.permutation([1, r.choice([2, 2.5, 3, 4]), r.choice([1, 2, 3])])])
    elif kind == 'uneven': d = np.concatenate([np.full(max(10, looks//2), step/v) for v in r.permutation([1, r.choice([1, 2, 4])])])
    else: d = np.full(looks, step)
    p = np.r_[0., np.cumsum(d)]
    if kind == 'uneven': near = np.minimum(np.r_[d[0], d], np.r_[d, d[-1]]); p = p + r.uniform(-1, 1, len(p))*r.uniform(.05, .25)*near
    own = np.maximum(np.r_[0., d], np.r_[d, 0.])
    if kind == 'gap': cut = r.integers(len(p)//4, len(p)//2); wide = r.integers(4, 12); p = np.r_[p[:cut], p[cut:]+wide*step]
    if kind == 'missing': keep = np.ones(len(p), bool); keep[r.choice(np.arange(3, len(p)-3), max(1, len(p)//25), replace=False)] = False; p, own = p[keep], own[keep]
    return p, own
while time.time() < end:
    number += 1; r = np.random.default_rng([seed, number]); kinds = [str(r.choice(['even', 'even', 'steps', 'uneven', 'gap', 'missing'])) for _ in range(2)]
    a, astep = axis(r, r.choice([.1, .25, .5, 1.]), int(r.integers(25, 110)), kinds[0]); f, fstep = axis(r, r.choice([.01, .02, .04]), int(r.integers(25, 90)), kinds[1])
    if a[-1] > 85 or a[-1] < 3 or len(a)*len(f) > 14000 or len(a) < 20: continue
    f = f+r.choice([2., 6., 9.]); start = r.choice([-a[-1]/2, r.uniform(0, 360), 360-a[-1]/2, 0.]); body = r.random() < .3; elevation = float(r.choice([0., 0., 20.]))
    look = np.radians(start+a) if not body else np.radians(270.-(start+a)); cosine = np.cos(np.radians(elevation)); across = C/(4*f[-1]*1e9*np.radians(astep)*cosine); along = C/(4*fstep.max()*1e9*cosine)
    los, side = np.column_stack((np.sin(look), np.cos(look))), np.column_stack((np.cos(look), -np.sin(look)))
    ok = lambda p, some=slice(None): (np.abs(p@los[some].T) <= along).all(-1) & (np.abs(p@side[some].T) <= across[some]).all(-1)
    size = 1.5*max(across.min(), min(along, across.max()*3)); q = r.uniform(-1, 1, (20000, 2))*[[along*1.5+across.max()*1.5]]
    inside = q[ok(q/.93)]
    if len(inside) < 3: continue
    at = inside[r.integers(len(inside))]; z = np.exp(-4j*np.pi*1e9/C*cosine*(los@at)[:, None]*f)
    order = np.argsort((start+a) % 360); extra = dict(time_convention='exp(+jwt)'); extra |= dict(imaging_coordinate_convention='vehicle_coming_from_cos_sin_v1') if body else {}
    g = RcsGrid(((start+a) % 360)[order], np.array([elevation]), f, ['HH'], z[order][:, None, :, None].astype(np.complex64), units=dict(azimuth='deg', elevation='deg', frequency='GHz'), extra=extra)
    flips = dict(flip_x=bool(r.random() < .2), flip_y=bool(r.random() < .2)); center = dict(aperture_center_degrees=float(start+a[-1]/2+r.uniform(-20, 20))) if r.random() < .2 else {}
    text = f"{'even' if set(kinds) == {'even'} else 'other'} | {number}: azimuth {kinds[0]}, {len(a)} looks over {a[-1]:.1f} deg from {start:.1f}, steps {np.diff(a).min():.3f} to {np.diff(a).max():.3f}; frequency {kinds[1]}, {len(f)} from {f[0]:.1f} GHz, steps {np.diff(f).min()*1e3:.1f} to {np.diff(f).max()*1e3:.1f} MHz; elevation {elevation:.0f}, body frame {body}, flips {flips['flip_x']:d}{flips['flip_y']:d}, center {center.get('aperture_center_degrees', 0)-(start+a[-1]/2) if center else 'auto'}; target {at.round(2)}"
    for w in (r.permutation(3)[0], 3+r.permutation(3)[0]):
        mode, way = WAYS[w]
        try: bands = form_isar(g, aperture_mode=mode, reconstruction=way, composite_side=128, **flips, **(center if mode == 'coherent' else {}))[0]
        except Exception as e: print('ERROR', type(e).__name__, str(e)[:120], WAYS[w], text, flush=True); continue
        if len(bands) != 1: continue
        b = bands[0]; m = np.array(b['magnitude'], float); x, y = np.asarray(b['x_range']), np.asarray(b['y_range']); m = m if m.shape == (len(x), len(y)) else m.T; shown = blank_unsupported(b, m.copy())
        con = b['image_contract']; bx, by = np.array(con['cross_range_basis'][:2]), np.array(con['range_basis'][:2]); here = (at@bx, at@by); apart = np.hypot((x-here[0])[:, None], (y-here[1])[None])
        sx, sy = (max(1, len(v)//160) for v in (x, y)); thin = np.s_[sx//2::sx, sy//2::sy]; P = x[thin[0], None, None]*bx+y[None, thin[1], None]*by; seen = np.isfinite(shown)[thin]
        fine = max(C/(2e9*np.ptp(f)*cosine), 0); cross = C/(2e9*f.mean()*cosine*min(np.radians(np.ptp(a)), np.radians(10) if mode == 'composite' else 9)); cell = 2.6*max(fine, cross, 2*(x[1]-x[0]), 2*(y[1]-y[0]))
        away = apart > cell; near = apart < cell/2; db = lambda v: 20*np.log10(max(float(np.nanmax(v)), 1e-6)) if np.isfinite(v).any() else np.nan
        level = db(shown[near]) if near.any() else np.nan; false = db(shown[away]) if (away & np.isfinite(shown)).any() else -99.
        if mode == 'coherent': good = ok(P)
        else:                                  # a place counts if one look of 10 degrees at most supports it
            good = np.zeros(seen.shape, bool)
            for s in b['composite_sublooks']: some = np.isin(np.round((start+a) % 360, 6), np.round(np.asarray(g.azimuths)[s['source_indices']] % 360, 6)); good |= ok(P, some)
        rows.append(((number, int(w)), level, false, float((seen & good).sum()/max(good.sum(), 1)), float(np.isfinite(shown).mean()), text))
store = np.empty(len(rows), object); store[:] = rows; np.savez(out, rows=store); print(len(rows), 'images of', number, 'tries', tree.rsplit('/', 1)[-1])
