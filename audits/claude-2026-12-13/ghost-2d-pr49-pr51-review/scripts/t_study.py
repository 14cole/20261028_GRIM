"""Codex contact study (three contact depths + Aitken) vs my FEM. usage: t_study.py ROOT REF.pkl [cases]"""
import sys, pickle, warnings, numpy as np
sys.path.insert(0, sys.argv[1]); ref = pickle.load(open(sys.argv[2], 'rb'))
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from scripts.check_twod_sheet_contact import study
from scene import ghost_text
ANG = [7., 46., 84., 171., 217.]
B0 = (-.12, -.045, -.022, .032, 3.4-.08j, 1+0j); B1 = (.055, .115, -.025, .028, 2.2-.18j, 1.1-.015j); Z = 120-35j
def mat(b, eps, mu): return b[:4] + (eps, mu)
def hi(eps): return dict(bodies=[mat(B0, eps, 1+0j), mat(B1, 2+0j, 1+0j)], sheets=[(-.045, .055, Z)])
cases = {'E': dict(bodies=[mat(B0, 12+0j, 1+0j), mat(B1, 9+0j, 2+0j)], sheets=[(-.045, .055, 377+0j)]),
         'Y': hi(40+0j), 'Y100': hi(100+0j), 'Zl': dict(bodies=[mat(B0, 4-20j, 1+0j), B1], sheets=[(-.045, .055, Z)])}
for name in sys.argv[3:] or cases:
    r = ref[name, True, 'inf']
    for n, deg in ((16, 1), (32, 1), (64, 1), (16, 2)):
        snap = build_geometry_snapshot(*parse_geometry(ghost_text(n=n, ys=0., **cases[name])))
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            try: s = study(snap, 1., ANG, 'meters', degree=deg)
            except Exception as exc: print(name, n, deg, type(exc).__name__, str(exc)[:150]); continue
        e = []
        for key in ('coarse', 'middle', 'fine', 'aitken'):
            if any(a[key] is None for a in s['amplitudes']): e.append(float('nan')); continue
            f = np.array([complex(*a[key]) for a in s['amplitudes']]); e.append(np.max(abs(f-r))/np.max(abs(r)))
        hm = [min(min(c['panel_lengths_m']) for c in l['contacts']) for l in s['levels']]
        print('%-4s P%d n=%-3d panels %s  h_min %s | error vs FEM: coarse %.2e middle %.2e fine %.2e Aitken %.2e | estimates given %d/5' % (
            name, deg, n, [l['panels'] for l in s['levels']], ['%.1e' % h for h in hm], *e, sum(a['aitken'] is not None for a in s['amplitudes'])), flush=True)
