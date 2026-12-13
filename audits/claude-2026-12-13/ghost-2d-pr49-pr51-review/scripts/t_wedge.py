"""Independent check of the junction exponent used for screening: finite-difference angular
eigenproblem  -(p u')' = nu^2 p u on (0, 2pi), Neumann at the card (both faces), p = 1 in air, 1/eps in the solid.
usage: t_wedge.py ROOT"""
import sys, math, numpy as np, scipy.linalg as sl
sys.path.insert(0, sys.argv[1])
from ghost_backend.twod.geometry import _wedge_exponent, sheet_junction_nu
def mine(sectors, n=6000):
    # P1 FEM on a mesh aligned with sector boundaries
    edges = [0.]; w = []
    for width, p in sectors:
        m = max(8, int(round(n*width/(2*math.pi)))); h = width/m
        edges += list(edges[-1] + h*np.arange(1, m+1)); w += [(h, p)]*m
    N = len(edges); K = np.zeros((3, N)); M = np.zeros((3, N))   # banded symmetric (upper form rows: 0 super, 1 diag)
    Kd = np.zeros(N); Ko = np.zeros(N-1); Md = np.zeros(N); Mo = np.zeros(N-1)
    for i, (h, p) in enumerate(w):
        Kd[i] += p/h; Kd[i+1] += p/h; Ko[i] -= p/h; Md[i] += p*h/3; Md[i+1] += p*h/3; Mo[i] += p*h/6
    vals = sl.eigh(np.diag(Kd)+np.diag(Ko, 1)+np.diag(Ko, -1), np.diag(Md)+np.diag(Mo, 1)+np.diag(Mo, -1), eigvals_only=True, subset_by_index=[0, 2])
    return math.sqrt(max(vals[1], 0.))   # first non-zero eigenvalue (constant mode is nu = 0)
print('contact                      eps    GHOST wedge   mine      flat formula')
for eps in (2.2, 3.4, 5.83, 12., 40., 100.):
    for label, (a, b) in {'perpendicular, flat face': (90, 180), 'oblique 45 deg, flat face': (45, 180), 'oblique 20 deg, flat face': (20, 180),
                          'outer corner (90 deg solid), bisector': (135, 90), 'outer corner, along one face extension': (90, 90),
                          'inner corner (270 deg solid), bisector': (45, 270)}.items():
        # counter-clockwise from the card: air a, solid b, air rest
        sec = [(math.radians(a), 1.), (math.radians(b), 1./eps), (math.radians(360-a-b), 1.)]
        g = _wedge_exponent(sec, True, 'TE'); m = mine([s for s in sec if s[0] > 0], 2400)
        print('%-40s %6.2f  %.4f       %.4f    %.4f   %s' % (label, eps, g, m, sheet_junction_nu(eps), '' if abs(g-m) < 2e-3 else 'MISMATCH'))
