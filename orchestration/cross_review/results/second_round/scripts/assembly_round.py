"""How far the outward direction that Assembly takes from a mesh is from that of the true round shape."""
import sys, numpy as np
from ref import *
from GRIM_Backend.assembly.line_points import Skin, lay_line, CsvLine
from GRIM_Backend.assembly.placed_points import lay_points, CsvPoints
from GRIM_Backend.geometry.surface import TriangleSurface
rng = np.random.default_rng(1)
def revolve(profile, sides, stagger=False, jitter=0., axial=None):
    """closed body of revolution about y: profile [(rho, y)...] from tail to nose"""
    prof = np.asarray(profile, float); rings = []
    for i, (r, y) in enumerate(prof):
        ph = 2*np.pi*(np.arange(sides) + (.5*(i % 2) if stagger else 0) + (rng.uniform(-jitter, jitter, sides) if r > 0 else 0))/sides
        rings.append(np.stack([r*np.sin(ph), np.full(sides, y), r*np.cos(ph)], -1))
    T = []
    for A, B in zip(rings[:-1], rings[1:]):
        for i in range(sides):
            j = (i+1) % sides
            for t in ([A[i], B[i], A[j]], [A[j], B[i], B[j]]):
                t = np.array(t)
                if np.linalg.norm(np.cross(t[1]-t[0], t[2]-t[0])) > 1e-12: T.append(t)
    T = np.array(T)
    vol = np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum()
    return T if vol > 0 else T[:, ::-1]
def report(name, T, P, N, lam=.03):
    S = Skin(TriangleSurface(T)); limit = min(1e-3, 15*lam/720)
    n = np.full((len(P), 3), np.nan)
    places, flat = S.nearest(P)
    off = np.linalg.norm(P-places, axis=1)
    laid = lay_points(CsvPoints(tuple('' for _ in P), P, n.copy(), np.full(len(P), np.nan), np.cross(N, np.roll(N, 1, 1)+[.1, .2, .3]), tuple(range(len(P)))), S, scale=1., limit=limit)
    e = np.degrees(np.arccos(np.clip(np.sum(laid.outward*N, 1), -1, 1))); f = np.degrees(np.arccos(np.clip(np.sum(flat*N, 1), -1, 1)))
    ok = off < limit
    print(f'{name:46s} on it {ok.mean()*100:5.1f}%  direction off: median {np.median(e[ok]):.3f} 95% {np.percentile(e[ok], 95):.3f} worst {e[ok].max():.2f} deg | of the flat triangle: median {np.median(f[ok]):.2f} worst {f[ok].max():.2f}')
    return e, off
R, L = .1, 1.
def tube_points(m):
    ph = rng.uniform(0, 2*np.pi, m); y = rng.uniform(-.45, .45, m)*L; N = np.stack([np.sin(ph), 0*ph, np.cos(ph)], -1)
    return R*N + np.stack([0*y, y, 0*y], -1), N
for sides in (24, 36, 48, 72, 120):
    for nax in (1, 20):
        prof = [(0, -L/2)] + [(R, y) for y in np.linspace(-L/2, L/2, nax+1)] + [(0, L/2)]
        for st in (False, True):
            P, N = tube_points(300); report(f'tube {sides} sides, {nax} rings, stagger {st}', revolve(prof, sides, st), P, N)
P, N = tube_points(300); report('tube 48 sides 20 rings jitter .2', revolve([(0, -L/2)] + [(R, y) for y in np.linspace(-L/2, L/2, 21)] + [(0, L/2)], 48, True, .2), P, N)
# ogive nose
def ogive(m):
    y = np.linspace(0, .4, m); rho = R*(1-(y/.4)**2)
    return y, rho
for m, sides in ((10, 36), (20, 48), (40, 72)):
    y, rho = ogive(m); prof = [(0, -.5), (R, -.5), (R, 0.)] + list(zip(rho[1:], y[1:]))
    yy = rng.uniform(.0, .395, 400); rr = R*(1-(yy/.4)**2); sl = -2*R*yy/.4**2; ph = rng.uniform(0, 2*np.pi, 400)
    nr, ny = 1/np.sqrt(1+sl**2), -sl/np.sqrt(1+sl**2)
    P = np.stack([rr*np.sin(ph), yy, rr*np.cos(ph)], -1); N = np.stack([nr*np.sin(ph), ny, nr*np.cos(ph)], -1)
    e, off = report(f'ogive {m} rings {sides} sides', revolve(prof, sides, False), P, N)
    i = np.argmax(np.where(off < 6.2e-4, e, 0)); print('   worst at rho, y', rr[i], yy[i])
