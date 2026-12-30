"""GHOST 2-D, UPD-252: GHOST's example drawings with the window's new default (fixed mesh, P3, local sizing), with Automatic and with 20 linear panels per wavelength, against two much finer meshes.
examples_fine.py CHECKOUT GHZ [GHZ ...] [only=PART OF A NAME]      errors in percent of the peak; "sure" = how far the two fine meshes (P3 at 4 times and P2 at 6 times the density, for large drawings both at twice) are apart"""
import os, sys, time, warnings, pathlib; warnings.simplefilter('ignore'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); sys.path[:0] = [sys.argv[1]+'/tools/GHOST']
import numpy as np
from ghost_backend.execution.options import automatic_options
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.runs.quality import scale_snapshot_panel_density
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
root = pathlib.Path(sys.argv[1])/'tools/GHOST/ghost_backend/geometry/geometries'; only = next((a[5:] for a in sys.argv if a.startswith('only=')), ''); LOOKS = [float(v) for v in range(0, 360, 5)]
def field(r): return np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['co_solved_samples'][p]] for p in ('VV', 'HH')])
PANELS = [0]; UNITS = ['meters']
def fixed(s, ghz, order=3, sizing='local', factor=1):
    r = solve_monostatic_rcs_2d(scale_snapshot_panel_density(s, factor) if factor != 1 else s, [ghz], LOOKS, geometry_units=UNITS[0], execution_options=dict(automatic_options(), basis_order=order, mesh_strategy=sizing, mesh_grading=True)); PANELS[0] = r['metadata']['panel_count']; return field(r)
def auto(s, ghz): return field(solve_monostatic_rcs_2d_certified(s, [ghz], LOOKS, geometry_units=UNITS[0], execution_options=automatic_options()))
worst = {}
for ghz in map(float, [a for a in sys.argv[2:] if '=' not in a]):
    for path in [root/'coating_examples/2d_outer_envelope.geo', *sorted((root/'material_examples').glob('*.geo'))]:
        if only not in path.name: continue
        s = load_geometry_snapshot(str(path), {})[0]; UNITS[0] = 'inches' if 'units: inches' in path.read_text().lower() else 'meters'; thin = 'thin_dielectric' in path.name; out = {}
        try:
            for name, run in (('default', lambda: fixed(s, ghz, 1 if thin else 3)), ('fine', lambda: fixed(s, ghz, 1 if thin else 3, 'global', 8 if thin else 4 if PANELS[0] < 60 else 2)), ('Automatic', lambda: auto(s, ghz)), ('P1 before', lambda: fixed(s, ghz, 1, 'global')), ('other', lambda: fixed(s, ghz, 1 if thin else 2, 'global', 5 if thin else 6 if PANELS[0] < 400 else 3))): t = time.time(); out[name] = run(); out[name+' s'] = time.time()-t
        except Exception as exc: print(f'{ghz:g} GHz {path.name}: {type(exc).__name__}: {str(exc)[:130]}'); continue
        peak = abs(out['fine']).max(1)[:, None]; off = {name: 100*(abs(out[name]-out['fine'])/peak).max(1) for name in ('default', 'Automatic', 'P1 before', 'other')}
        print(f"{ghz:g} GHz {path.name:34s} {'P1 taken by hand ' if thin else ''}VV, HH in % of the peak: "+'; '.join(f"{ {'other': 'sure to'}.get(name, name)} {v[0]:.3f} {v[1]:.3f}" for name, v in off.items())+f"   ({out['default s']:.1f} and {out['Automatic s']:.1f} s)", flush=True)
        for name in off: worst[name] = max(worst.get(name, 0), off[name].max())
print('=== largest: '+', '.join(f"{ {'other': 'fine meshes apart'}.get(name, name)} {v:.3f}%" for name, v in worst.items()))
