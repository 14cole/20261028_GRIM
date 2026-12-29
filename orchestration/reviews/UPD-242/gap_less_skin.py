"""The effect of a gap, step, groove or bead: a panel with it less the same panel without it, as Assembly's line parts use it. Automatic against a much finer mesh.
gap_less_skin.py CHECKOUT SEED SECONDS [large]     random panels, 80 to 300 mm by 20 to 80 mm, 1 to 10 GHz (large: 300 to 450 mm by 40 to 100 mm, 6 to 14 GHz, on both sides of the 512 elements from which Automatic begins with a coarser mesh); looks from 15 to 165 degrees (the gap's side is up, 90 = square to the skin)
Run it for the version before and the one after: the same seed gives the same panels."""
import os, sys, time, warnings; warnings.simplefilter('ignore'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
sys.path[:0] = [sys.argv[1]+'/tools/GHOST', os.path.dirname(os.path.abspath(__file__))]
from small_bodies import field
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.execution.options import automatic_options
from ghost_backend.runs.quality import scale_snapshot_panel_density
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
LARGE = 'large' in sys.argv; seed, limit = int(sys.argv[2]), float(sys.argv[3]); LOOKS = [float(v) for v in np.linspace(15, 165, 16)]
def snap(parts, material=''):
    text = 'Title: panel\n'
    for i, (properties, points, closed) in enumerate(parts):
        ends = np.roll(points, -1, 0) if closed else points[1:]; text += f'Segment: part{i} {properties.split()[0]}\nproperties: {properties}\n'+''.join('{:.15g} {:.15g} {:.15g} {:.15g}\n'.format(*p, *q) for p, q in zip(points, ends))
    return build_geometry_snapshot(*parse_geometry(text+f'IBCS_Resistances:\n\nDielectrics:\n{material}\n'))
def panel(rng):
    """(name, with it, without it): the skin runs from left to right at the top, drawn clockwise."""
    u = rng.uniform; a, h = (u(.3, .45)/2, u(.04, .1)) if LARGE else (u(.08, .3)/2, u(.02, .08)); bow = u(0, .02) if rng.random() < .4 else 0.; top = lambda x: -bow*(np.asarray(x)/a)**2; kind = str(rng.choice(['open gap', 'filled gap', 'V groove', 'step', 'bead', 'two filled gaps', 'filled V groove']))
    w = 10**u(-3.3, -2.); d = 10**u(-3., np.log10(min(.8*h, .03))); x0 = u(-.4, .3)*a; grid = np.linspace(-a, a, 13 if bow else 2); skin = lambda lo, hi: np.stack([(x := np.r_[lo, grid[(grid > lo+1e-4) & (grid < hi-1e-4)], hi]), top(x)], 1)
    foot = np.array([[a, -h-bow], [-a, -h-bow]]); plain = snap([('2 0 0 0 0', np.vstack([skin(-a, a), foot]), 1)]); eps = f'1 {u(1.5, 6):.4g} {-u(0, .5):.4g} 1 0'; hole = lambda x, w, d, v: np.array([[x, top(x)], [x+w/2, top(x)-d], [x+w, top(x+w)]]) if v else np.array([[x, top(x)], [x, top(x)-d], [x+w, top(x+w)-d], [x+w, top(x+w)]])
    name = f'{kind} {1e3*w:.2f} x {1e3*d:.1f} mm'+(f', bowed {1e3*bow:.0f} mm' if bow else '')
    if kind in ('open gap', 'V groove'): return name, snap([('2 0 0 0 0', np.vstack([skin(-a, x0), hole(x0, w, d, kind[0] == 'V')[1:-1], skin(x0+w, a), foot]), 1)]), plain
    if kind == 'step': d = min(d, .004); return f'step {1e3*d:.2f} mm', snap([('2 0 0 0 0', np.vstack([skin(-a, x0), skin(x0, a)+[0, d], foot]), 1)]), plain
    if kind == 'bead': d = min(d, .003); return f'bead {1e3*w:.2f} x {1e3*d:.2f} mm', snap([('2 0 0 0 0', np.vstack([skin(-a, x0), [[x0, top(x0)+d], [x0+w, top(x0+w)+d]], skin(x0+w, a), foot]), 1)]), plain
    holes = [(x0, w, d)]+([(x0+w+u(.005, .3*a), w*u(.5, 1.5), d*u(.5, 1))] if kind[0] == 't' else []); parts, at = [], -a; metal = [foot]
    for x, wide, deep in holes: metal.append(skin(at, x)); at = x+wide; parts += [('3 0 0 1 0', np.array([[x, top(x)], [x+wide, top(x+wide)]]), 0), ('4 0 0 1 0', hole(x, wide, deep, 'V' in kind), 0)]
    last = skin(at, a); first = np.vstack([last, metal[0], metal[1]]); return name, snap([('2 0 0 0 0', first, 0)]+[('2 0 0 0 0', m, 0) for m in metal[2:]]+parts, eps), plain
OPTIONS = dict(assembly_threads=1, blas_threads=1); rows = []; begun = time.time(); k = 0; db = lambda v: 20*np.log10(np.maximum(np.abs(v), 1e-300))
while time.time()-begun < limit:
    rng = np.random.default_rng([seed, k]); k += 1; name, there, plain = panel(rng); ghz = float(rng.choice([6., 10., 14.] if LARGE else [1., 2., 3., 6., 10.]))
    sizes = []; keep = lambda r: (sizes.append(f"{r['metadata'].get('polynomial_degree', 1)}:{r['metadata']['panel_count']}"), field(r))[1]
    auto = lambda s: keep(solve_monostatic_rcs_2d_certified(s, [ghz], LOOKS, geometry_units='meters', execution_options=dict(automatic_options(), **OPTIONS)))
    fine = lambda s, order, factor: field(solve_monostatic_rcs_2d(scale_snapshot_panel_density(s, factor), [ghz], LOOKS, geometry_units='meters', execution_options=dict(basis_order=order, mesh_strategy='global', factorization='dense', **OPTIONS)))
    try: t = time.time(); got = auto(there)-auto(plain); t = time.time()-t; ref = fine(there, 3, 1.05 if LARGE else 2.)-fine(plain, 3, 1.05 if LARGE else 2.); other = fine(there, 2, 1.5 if LARGE else 3.)-fine(plain, 2, 1.5 if LARGE else 3.)
    except Exception as exc: print(f'{k-1:4d} {name}, {ghz:g} GHz: {type(exc).__name__}: {str(exc)[:150]}'); continue
    strong = np.abs(ref) > .1*np.abs(ref).max(1, keepdims=True); off = [np.abs(db(got[p])-db(ref[p]))[strong[p]].max() for p in (0, 1)]; sure = np.abs(db(other)-db(ref))[strong].max(); rows.append((*off, sure, t)); print(f'{k-1:4d} {name}, {ghz:g} GHz: VV {off[0]:.2f}, HH {off[1]:.2f} dB off within 20 dB of its peak (fine meshes: {sure:.2f}), {t:.1f} s, degree:panels {sizes[0]} and {sizes[1]}', flush=True)
v = np.array(rows); ok = v[:, 2] < .1; print(f'=== seed {seed}: {len(v)} panels, {(~ok).sum()} left out (their fine meshes differ by more than 0.1 dB); largest error in VV median {np.median(v[ok, 0]):.2f}, worst {v[ok, 0].max():.2f} dB; in HH median {np.median(v[ok, 1]):.2f}, 90% {np.quantile(v[ok, 1], .9):.2f}, worst {v[ok, 1].max():.2f} dB; more than 3 dB off: {(v[ok, :2].max(1) > 3).sum()} of {ok.sum()}')
