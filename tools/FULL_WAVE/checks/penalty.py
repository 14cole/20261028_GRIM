"""Broken half-RWG edge-penalty prototype. No nonconforming mortar terms.

The connected reference uses the same pair matrix. Explicitly test the
cost in conditioning of forcing the two traces to cancel by a penalty.
"""
import numpy as np
from scipy.linalg import solve
from time import perf_counter
from .reference import C, incident, element_pairs, incidence
from .metrics import score, report
from orchestration.checks.full_wave import bodies


def main():
    t = bodies.ball_mesh(.1, 1)
    k = np.pi*1.e9/C
    r, v, _ = bodies.looks_of(np.arange(0., 360., 10.), np.zeros(36))
    b = incident(t, k, r, v)
    rows, cols = np.triu_indices(len(t))
    z = np.zeros((len(t), 3, len(t), 3), complex)
    for start in range(0, len(rows), 64):
        i, j = rows[start:start+64], cols[start:start+64]
        q = element_pairs(t, i, j, k, 4, True)
        z[i, :, j] = q
        z[j, :, i] = q.transpose(0, 2, 1)
    z = z.reshape(len(b), len(b))
    z = .5*(z+z.T)
    a = incidence(t).toarray()
    g = abs(a) @ abs(a).T
    ref = -1j*k/(4*np.pi)*np.sum(b*(a@solve(a.T@z@a, a.T@b)), 0)
    for alpha in (0., 1., 100., 1e4, 1e6):
        w = (z+alpha*g) if alpha else a.T@z@a
        cond = float(np.linalg.cond(w))
        start = perf_counter()
        x = solve(w, b) if alpha else a@solve(w, a.T@b)
        f = -1j*k/(4*np.pi)*np.sum(b*x, 0)
        report('edge_penalty' if alpha else 'conforming', start, penalty=alpha,
               unknowns=len(w), condition=cond, relative_jump=float(np.linalg.norm(abs(a.T)@x)/np.linalg.norm(x)),
               vs_series=score(f, bodies.ball_field(.1, .5)), **score(f, ref))


if __name__ == '__main__':
    main()
