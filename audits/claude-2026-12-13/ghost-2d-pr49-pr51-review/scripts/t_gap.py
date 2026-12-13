"""Card end 10 um from an eps=40 body: GHOST with a hand-graded geometry (vertices placed geometrically toward the gap)
against my FEM reference KY5, and GHOST on the plain geometry. usage: t_gap.py ROOT REF.pkl"""
import sys, pickle, numpy as np
from gh import run; from scene import ghost_text
root = sys.argv[1]; ref = pickle.load(open(sys.argv[2], 'rb')); ANG = [7., 46., 84., 171., 217.]
gap = 1e-5; xf = -.045; x0 = xf + gap
def sub(a, b, m): return [tuple(np.array(a) + (np.array(b) - np.array(a))*i/m) for i in range(m)]
def manual(K, m, eps=40.):
    g = [.02*2.**-k for k in range(K + 1)]
    ys = sorted(set([-.022, .032] + [-v for v in g] + g + [0.]))            # right face of the left body, graded toward y = 0
    left = sub((-.12, -.022), (-.12, .032), m) + sub((-.12, .032), (xf, .032), m) + [(xf, y) for y in ys[::-1]][:-1] + sub((xf, -.022), (-.12, -.022), m)
    right = sub((.055, -.025), (.055, 0.), m//2) + sub((.055, 0.), (.055, .028), m//2) + sub((.055, .028), (.115, .028), m) + sub((.115, .028), (.115, -.025), m) + sub((.115, -.025), (.055, -.025), m)
    card = [(x0, 0.)] + [(x0 + v, 0.) for v in g[::-1]] + sub((x0 + .02, 0.), (.055, 0.), m)[1:] + [(.055, 0.)]
    def seg(p, closed): q = p + ([p[0]] if closed else []); return ['%.15g %.15g %.15g %.15g' % (*a, *b) for a, b in zip(q[:-1], q[1:])]
    L = ['Title: gap', 'Segment: a 3', 'properties: 3 2 0 1 0'] + seg(left, True) + ['', 'Segment: b 3', 'properties: 3 2 0 2 0'] + seg(right, True)
    L += ['', 'Segment: card 1', 'properties: 1 2 10 0 0'] + seg(card, False) + ['', 'IBCS_Resistances:', '10 constant 120 -35 0 0', '', 'Dielectrics:', '1 %g 0 1 0' % eps, '2 2 0 1 0', '']
    return '\n'.join(L)
rv, rh = ref['KY5', True, 'inf'], ref['KY5', False, 'inf']
def rel(a, b): return np.max(abs(a-b))/np.max(abs(b))
B0 = (-.12, -.045, -.022, .032, 40+0j, 1+0j); B1 = (.055, .115, -.025, .028, 2+0j, 1+0j)
for n in (16, 64, 128):
    r = run(root, ghost_text([B0, B1], [(x0, .055, 120-35j)], 0., n=n), 1., ANG)
    print('plain geometry, %3d panels per edge : unknowns %5s  VV vs FEM %.2e  HH vs FEM %.2e' % (n, r.get('dense_largest_system'), rel(r['VV'][0], rv), rel(r['HH'][0], rh)), flush=True)
prev = None
for K, m in ((8, 24), (12, 24), (16, 24), (16, 48), (20, 48)):
    r = run(root, manual(K, m), 1., ANG)
    if r.get('error'): print(K, m, r['error'][:200]); continue
    print('hand-graded to %.1e m, %2d pieces/edge: unknowns %5s  VV vs FEM %.2e  HH vs FEM %.2e  cond %.1e%s' % (.02*2.**-K/2, m, r['dense_largest_system'], rel(r['VV'][0], rv), rel(r['HH'][0], rh), r['condition_est_max'],
          '' if prev is None else '  change from previous row %.1e' % rel(r['VV'][0], prev)), flush=True)
    prev = r['VV'][0]
