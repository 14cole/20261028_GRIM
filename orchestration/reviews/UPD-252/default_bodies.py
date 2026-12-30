"""GHOST 2-D, UPD-252: the new usual choice of the window (Fixed, not checked, P3, local material sizing, the drawing's own panels) on random bodies, beside Automatic, both against a finer mesh.
default_bodies.py CHECKOUT SEED FIRST LAST SECONDS [order=3] [global] [large=2.5]     bodies FIRST to LAST-1 of a seed (15 kinds; seeds from 100 on: five kinds of absorbers), from UPD-242/small_bodies.py; large: every body that many times larger
For each body: refused or not, error in % of the peak and in dB within 30 dB of it, panels and time."""
import os, sys, time, warnings; warnings.simplefilter('ignore'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [sys.argv[1]+'/tools/GHOST', os.path.join(HERE, '../UPD-242')]
import small_bodies
from small_bodies import body, field
from ghost_backend.execution.options import automatic_options
from ghost_backend.runs.quality import scale_snapshot_panel_density
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
seed, first, last, limit = (int(a) for a in sys.argv[2:6]); word = dict(a.split('=') for a in sys.argv[6:] if '=' in a); order, large = int(word.get('order', 3)), float(word.get('large', 1))
ONE = dict(assembly_threads=1, blas_threads=1); USUAL = dict(automatic_options(), basis_order=order, mesh_strategy='global' if 'global' in sys.argv else 'local', **ONE); db = lambda v: 20*np.log10(np.maximum(np.abs(v), 1e-300)); rows = []; begun = time.time(); refused = dict(auto=0, usual=0, only_usual=0)
for k in range(first, last):
    if time.time()-begun > limit: break
    kind, ghz, n, size, snap, looks, text = body(seed, k); looks = [float(v) for v in looks]; ghz *= large; got, why, t = {}, {}, {}
    for name, run in (('auto', lambda: solve_monostatic_rcs_2d_certified(snap, [ghz], looks, geometry_units='meters', execution_options=dict(automatic_options(), **ONE))), ('usual', lambda: solve_monostatic_rcs_2d(snap, [ghz], looks, geometry_units='meters', execution_options=USUAL)),
                      ('fine', lambda: solve_monostatic_rcs_2d(scale_snapshot_panel_density(snap, 1.8), [ghz], looks, geometry_units='meters', execution_options=dict(basis_order=3, mesh_strategy='global', factorization='dense', **ONE))),
                      ('other', lambda: solve_monostatic_rcs_2d(scale_snapshot_panel_density(snap, 2.6), [ghz], looks, geometry_units='meters', execution_options=dict(basis_order=2, mesh_strategy='global', factorization='dense', **ONE)))):
        start = time.time()
        try: r = run(); got[name] = field(r); why[name] = f"{r['metadata'].get('polynomial_degree', 1)}:{r['metadata']['panel_count']}"
        except Exception as exc: why[name] = f'{type(exc).__name__}: {str(exc)[:230]}'
        t[name] = time.time()-start
    what = f'{k:4d} {kind}, {ghz:g} GHz, {size*large:.2f} wavelengths, N {n}'; refused['auto'] += 'auto' not in got; refused['usual'] += 'usual' not in got; refused['only_usual'] += 'usual' not in got and 'auto' in got
    if 'usual' not in got and 'auto' in got: print(what, 'ONLY THE FIXED MESH IS REFUSED:', why['usual'], flush=True)
    if len(got) < 4: continue
    ref = got['fine']; top = np.abs(ref).max(1, keepdims=True); strong = np.abs(ref) > top*10**-1.5; sure = (np.abs(got['other']-ref)/top).max(); e = [(np.abs(got[w]-ref)/top).max() for w in ('auto', 'usual')]; b = [np.abs(db(got[w])-db(ref))[strong].max() for w in ('auto', 'usual')]; rows.append((*e, *b, sure, t['auto'], t['usual']))
    if e[1] > .004 or b[1] > .25: print(f"{what}: Automatic {100*e[0]:.3f}%, fixed {100*e[1]:.3f}% of the peak off, {b[0]:.2f} and {b[1]:.2f} dB within 30 dB of it (fine meshes differ by {100*sure:.3f}%); degree:panels {why['auto']} and {why['usual']}, {t['auto']:.1f} and {t['usual']:.1f} s", flush=True)
v = np.array(rows); ok = v[:, 4] < 2e-3; w = v[ok]
print(f"=== {sys.argv[1].rstrip('/').rsplit('/', 1)[-1]}, seed {seed}, bodies {first} to {k}, P{order} {USUAL['mesh_strategy']}: {len(v)} compared, {(~ok).sum()} left out (their fine meshes differ by more than 0.2%); refused by Automatic {refused['auto']}, by the fixed mesh {refused['usual']}, only by the fixed mesh {refused['only_usual']}")
print(f'    error in % of the peak, Automatic and fixed: median {100*np.median(w[:, 0]):.4f}, {100*np.median(w[:, 1]):.4f}; 95% {100*np.quantile(w[:, 0], .95):.3f}, {100*np.quantile(w[:, 1], .95):.3f}; largest {100*w[:, 0].max():.3f}, {100*w[:, 1].max():.3f}; within 30 dB of the peak at most {w[:, 2].max():.2f}, {w[:, 3].max():.2f} dB; time {w[:, 5].sum():.0f}, {w[:, 6].sum():.0f} s, longest {w[:, 5].max():.1f}, {w[:, 6].max():.1f} s')
