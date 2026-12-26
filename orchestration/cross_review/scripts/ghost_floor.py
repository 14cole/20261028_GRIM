"""GHOST finding 1, wider: how far off are round bodies of a weak material, by shape and panels per wavelength? ghost_floor.py SHAPE..."""
import os, sys, time
G = os.path.join(os.environ['TREE'], 'tools', 'GHOST'); sys.path.insert(0, G); os.chdir(G)
import numpy as np
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor as solve
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
lam = .299792458/6; r, h = .39*lam, .18*lam
SHAPES = dict(cone=[(0, h/2), (r, -h/2), (0, -h/2)], bicone=[(0, h/2), (r, 0), (0, -h/2)], can=[(0, h/2), (r, h/2), (r, -h/2), (0, -h/2)],
    big_cone=[(0, lam), (.8*lam, -lam), (0, -lam)], big_bicone=[(0, lam), (.8*lam, 0), (0, -lam)], drop=[(r*np.sin(t), r*np.cos(t)) for t in np.linspace(0, np.pi, 7)])
angles = [0., 30., 60., 90., 120., 150., 180.]


def run(p, n, e):
    t = 'Title: test\n' + ''.join(f'Segment: edge{i}\nproperties: 3 -{n} 0 1 0\n' + ' '.join(map(str, (*a, *b))) + '\n' for i, (a, b) in enumerate(zip(p, p[1:]))) + f'IBCS_Resistances:\nDielectrics:\n1 {e} 0 1 0\n'
    q = solve(build_geometry_snapshot(*parse_geometry(t)), [6.], angles, geometry_units='meters', workers=1)
    return np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in q['co_solved_samples'][k]] for k in ('VV', 'HH')]), q['metadata']['warnings']


db = lambda f: 10*np.log10(4*np.pi*abs(f)**2 + 1e-30)
for name in sys.argv[1:]:
    p = [(round(a, 12), round(b, 12)) for a, b in SHAPES[name]]
    for e in (1.05, 1.1, 1.3, 2.5):
        t0 = time.time(); ref, _ = run(p, 60, e); line = f'{name}, eps {e}: right (60 panels per wavelength): strongest {db(ref).max():.1f} dBsm, at 90 deg VV {db(ref)[0, 3]:.1f} HH {db(ref)[1, 3]:.1f}'
        for n in (10, 14, 20, 30):
            f, w = run(p, n, e); line += f' | {n}: strongest {db(f).max():.1f}, at 90 VV {db(f)[0, 3]:.1f} HH {db(f)[1, 3]:.1f}, largest error {100*abs(f-ref).max()/abs(ref).max():.0f} % of the peak{" WARNED" if w else ""}'
        print(line, f'[{time.time()-t0:.0f} s]', flush=True)
