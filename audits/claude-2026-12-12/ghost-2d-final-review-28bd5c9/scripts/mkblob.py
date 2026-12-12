"""Asymmetric test body with no mirror axis: a sheared kite with a three-lobe perturbation (meters, clockwise)."""
import sys, math, numpy as np
from pathlib import Path
out = Path(sys.argv[1])
def blob(n):
    t = math.pi - 2*math.pi*np.arange(n)/n
    x = np.cos(t) + .65*np.cos(2*t) - .65 + .12*np.sin(3*t + .9)
    y = 1.5*np.sin(t) + .30*x + .15*np.cos(3*t + .4)
    return np.column_stack((x, y))
def text(name, props, pts, diel=''):
    q = np.vstack((pts, pts[:1]))
    body = ''.join('{:.12g} {:.12g} {:.12g} {:.12g}\n'.format(*a, *b) for a, b in zip(q, q[1:]))
    return 'Title: {}\nSegment: body\nproperties: {}\n{}IBCS_Resistances:\n\nDielectrics:\n{}'.format(name, props, body, diel)
p = blob(900)
# checks: simple polygon, clockwise, no mirror axis
def cross(a, b, c): return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
m = blob(240); hits = 0
for i in range(240):
    for j in range(i+2, 240):
        if i == 0 and j == 239: continue
        a, b, c, d = m[i], m[(i+1) % 240], m[j], m[(j+1) % 240]
        if cross(a, b, c)*cross(a, b, d) < 0 and cross(c, d, a)*cross(c, d, b) < 0: hits += 1
area = .5*np.sum(p[:, 0]*np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1)*p[:, 1])
c = p.mean(0); q = p - c; ev, vec = np.linalg.eigh(q.T @ q)
worst = []
for ang in np.linspace(0, math.pi, 720, endpoint=False):
    nrm = np.array([math.cos(ang), math.sin(ang)]); r = q - 2*np.outer(q @ nrm, nrm)
    d = np.sqrt(((r[:, None, :] - q[None, ::3, :])**2).sum(-1)).min(1).max(); worst.append(d)
print('self-intersections', hits, 'signed area', round(area, 3), '(negative = clockwise)', 'best mirror mismatch', round(min(worst), 3), 'm of size', round(np.ptp(p[:, 0]), 2))
(out/'blob_pec.geo').write_text(text('blob_pec', '2 -20 0 0 0', p))
(out/'blob_diel.geo').write_text(text('blob_diel', '3 -20 0 1 0', blob(700), '1 5.0 -0.2 1.5 -0.1\n'))
