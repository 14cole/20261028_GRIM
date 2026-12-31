"""Research EFIE on flat and radially projected spherical elements.

RT0, BDM1 and RT1 use contravariant Piola maps. Tensor Gauss for
separated panels, a Duffy fan about each test node on the singular panel.
These slower discretizations have no dependency on the production kernel.
"""
import argparse
from time import perf_counter

import numpy as np
from scipy.linalg import solve
from scipy.sparse import coo_matrix
from scipy.spatial.distance import cdist

from orchestration.checks.full_wave import bodies
from .metrics import report, score
from .reference import C, rules


def basis(t, q, family, curved):
    p = q @ t
    vals, div = [], []
    for i in range(3):
        if family == 'rt0':
            vals.append(p-t[i])
            div.append(np.full(len(q), 2.))
        else:
            for j in [(i+1)%3, (i+2)%3]:
                vals.append(q[:, j, None]*(t[j]-t[i]))
                div.append(np.ones(len(q)))
    if family == 'rt1':
        for i in (0, 1):
            vals.append(q[:, i, None]*(p-t[i]))
            div.append(3*q[:, i]-1)
    v = np.stack(vals, 1)
    if curved:
        length = np.linalg.norm(p, axis=1)
        radius = np.linalg.norm(t[0])
        unit = p/length[:, None]
        v = (v - np.sum(v*unit[:, None], axis=2, keepdims=True)*unit[:, None])*(radius/length)[:, None, None]
        p = unit*radius
    return p, np.concatenate([v, np.stack(div, 1)[..., None]], axis=-1)/2


def connect(t, family):
    index = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)[1].reshape(-1, 3)
    entries = {}
    for m, tri in enumerate(index):
        for i in range(3):
            a, b = tri[(i+1)%3], tri[(i+2)%3]
            for j in ([None] if family == 'rt0' else [a, b]):
                entries.setdefault((min(a, b), max(a, b), j), []).append(1 if a<b else -1)
        if family == 'rt1':
            entries[(m,)] = [1]
            entries[(-m-1,)] = [1]
    cols, weights = [], []
    lookup = {key: i for i, key in enumerate(entries)}
    for m, tri in enumerate(index):
        for i in range(3):
            a, b = tri[(i+1)%3], tri[(i+2)%3]
            for j in ([None] if family == 'rt0' else [a, b]):
                cols.append(lookup[(min(a, b), max(a, b), j)])
                weights.append(1 if a<b else -1)
        if family == 'rt1':
            cols.extend([lookup[(m,)], lookup[(-m-1,)]])
            weights.extend([1, 1])
    return coo_matrix((weights, (np.arange(len(cols)), cols)), shape=(len(cols), len(entries))).tocsr()


def local(test, source, k):
    x, fx = test
    y, fy = source
    r = cdist(x, y)
    kernel = np.exp(-1j*k*r)/r
    return sum(scale*fx[:, :, i].T @ kernel @ fy[:, :, i]
               for i, scale in enumerate([1., 1., 1., -1/k**2]))


def self_pair(triangle, k, family, curved, n):
    q, w = rules(n, True)
    x, fx = basis(triangle, q, family, curved)
    z, wz = rules(n)
    mat = 0j
    for i in range(3):
        u = np.roll(np.eye(3), -i, axis=0)
        sub = q[:, None]*z[None, :, :1]+(z[:, 1:] @ u[1:])[None]
        y, fy = basis(triangle, sub.reshape(-1, 3), family, curved)
        r = np.linalg.norm(x[:, None]-y.reshape(len(q), -1, 3), axis=2)
        g = np.exp(-1j*k*r)/r*wz*(w*q[:, i])[:, None]
        temp = np.einsum('tq,tqai->tai', g, fy.reshape(len(q), len(z), -1, 4))
        mat += np.einsum('tai,tbi,i->ab', fx, temp, [1., 1., 1., -1/k**2])
    return mat


def run(t, k, r, pol, family, curved, n):
    a = connect(t, family)
    m = a.shape[0]//len(t)
    z = np.zeros((len(t), m, len(t), m), complex)
    b = np.empty((len(t), m, len(r)), complex)
    q, w = rules(n)
    cache = {}
    for i, tri in enumerate(t):
        x, fx = basis(tri, q, family, curved)
        cache[i] = x, fx*w[:, None, None]
        b[i] = np.einsum('ql,qai,li->al', np.exp(1j*k*(x@r.T)), cache[i][1][:, :, :3], pol)
        z[i, :, i] = self_pair(tri, k, family, curved, n)
        for j in range(i):
            z[i, :, j] = local(cache[i], cache[j], k)
            z[j, :, i] = z[i, :, j].T
    b = a.T@b.reshape(a.shape[0], -1)
    mat = a.T@z.reshape(a.shape[0], -1)@a
    mat = (mat+mat.T)/2
    return -(b*solve(mat, b)).sum(0), len(mat)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('level', type=int)
    p.add_argument('family', choices=['rt0', 'bdm1', 'rt1'])
    p.add_argument('order', type=int)
    p.add_argument('--curved', action='store_true')
    p.add_argument('--ghz', type=float, default=.5)
    args = p.parse_args()
    t = bodies.ball_mesh(.1, args.level)
    r, v, h = bodies.looks_of(np.arange(0., 360., 10.), np.zeros(36))
    ref = bodies.ball_field(.1, args.ghz)
    when = perf_counter()
    f, dof = run(t, 2*np.pi*1e9*args.ghz/C, np.vstack((r, r)), np.vstack((v, h)),
                 args.family, args.curved, args.order)
    report('elements', when, dof=dof, **vars(args), **score(f, ref))


if __name__ == '__main__':
    main()
