"""Exact 2-D solution: a groove in the flat top of a metal slab, minus the slab, seen from below to above the plane of the top."""
import math, os, sys, tempfile, warnings
from pathlib import Path
import numpy as np
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
ANGLES = [-10., -5., -2., -1., -.25, 0., .05, .25, 1., 2., 5., 10., 30.]
def solve(section, ghz):
    text = 'title: slab\nsegment: slab 2\nproperties: 2 -20 0 0 0\n' + ''.join(f'{a[0]:.12g} {a[1]:.12g} {b[0]:.12g} {b[1]:.12g}\n' for a, b in zip(section, section[1:])) + 'IBCS_Resistances:\nDielectrics:\n'
    with tempfile.TemporaryDirectory(dir='.') as folder:
        path = Path(folder)/'wing.geo'; path.write_text(text); snapshot = load_geometry_snapshot(str(path), {})
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        out = solve_monostatic_rcs_2d(snapshot[0] if isinstance(snapshot, tuple) else snapshot, [ghz], ANGLES, geometry_units='meters')
    rows = out['co_solved_samples']
    return {p: np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in rows[p]]) for p in ('VV', 'HH')}
L, H = .4, .1
for ghz, w, h in ((3., .012, .02), (6., .012, .02), (3., .03, .01)):
    top = [[-L/2, 0], [-w/2, 0], [-w/2, -h], [w/2, -h], [w/2, 0], [L/2, 0]]; plain = [[-L/2, 0], [L/2, 0]]
    rest = [[L/2, -H], [-L/2, -H], [-L/2, 0]]
    a, b = solve(np.array(top+rest), ghz), solve(np.array(plain+rest), ghz)
    k = 2*np.pi*ghz*1e9/299792458
    print(f'{ghz:g} GHz, groove {w*1e3:g} mm wide {h*1e3:g} mm deep; dB of 1 m of line; degrees above the skin:', *(f'{x:g}' for x in ANGLES))
    for p in ('VV', 'HH'):
        d = a[p]-b[p]                       # B; sigma of a line of 1 m seen square: (1/(4 pi))|B|^2
        print('  ', p, ' '.join(f'{10*np.log10(abs(x)**2/(4*np.pi)+1e-30):6.1f}' for x in d))
