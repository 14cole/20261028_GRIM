"""The reviewer's own cone of a weak material (GHOST finding 1): is it accepted, and with what field at 90 degrees?"""
import os, sys, warnings
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST')); warnings.simplefilter('ignore')
import numpy as np
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor as solve
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
L = .299792458/6; h, r, z0 = .18*L, .39*L, .06*L
p = [(0, z0+h/2), (r, z0-h/2), (0, z0-h/2)]
for d, e in [(14, 1.02), (14, 1.), (48, 1.02)]:
    t = f'Title: test\nSegment: edge0\nproperties: 3 -{d} 0 1 0\n'+''.join(' '.join(map(str, (*a, *b)))+'\n' for a, b in zip(p, p[1:]))+f'IBCS_Resistances:\nDielectrics:\n1 {e} 0 1 0\n'
    try:
        q = solve(build_geometry_snapshot(*parse_geometry(t)), [6.], [0., 33., 60., 90., 125., 180.], geometry_units='meters', workers=1)
        w = q['co_solved_samples']['VV'][3]; f = complex(w['rcs_amp_real'], w['rcs_amp_imag']); print(d, 'panels per wavelength, eps', e, '| field at 90 deg', f, '| warnings', q['metadata']['warnings'], flush=True)
    except Exception as x: print(d, 'panels per wavelength, eps', e, '|', type(x).__name__, str(x)[:200], flush=True)
