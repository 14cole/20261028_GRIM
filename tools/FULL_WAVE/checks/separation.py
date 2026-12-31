"""Separated-kernel study for FMM, SVD and butterfly middle-level blocks.

Physical primitive is the Helmholtz single layer. Scalar samples are
not a direct prediction for a factored Maxwell system.
"""
import numpy as np
from scipy.linalg import svd
from scipy.special import spherical_jn, spherical_yn, eval_legendre
from scipy.spatial.distance import cdist
from time import perf_counter
from .metrics import report


def diagonal(k, x, y, center, order):
    t, w = np.polynomial.legendre.leggauss(order+1)
    m = 2*order+2
    phi = np.arange(m)*2*np.pi/m
    z = np.repeat(t, m)
    u = np.sqrt(1-z*z)*np.exp(1j*np.tile(phi, len(t)))
    directions = np.column_stack([u.real, u.imag, z])
    a = np.linalg.norm(center)
    c = directions @ center / a
    transfer = 0j
    for l in range(order+1):
        hankel = spherical_jn(l, k*a)-1j*spherical_yn(l, k*a)
        transfer += (2*l+1)*(-1j)**l*hankel*eval_legendre(l, c)
    transfer *= -1j*k*np.repeat(w, m)/(2*m)
    v = np.exp(1j*k*(directions@y.T))
    p = np.exp(-1j*k*((x-center)@directions.T))
    return p*transfer, v


def block_svd(g, split, tol):
    parts = []
    for sub in np.split(g, split, axis=0):
        row = []
        for block in np.split(sub, split, axis=1):
            u, s, v = svd(block, full_matrices=False)
            rank = int(np.sum(s>tol*s[0]))
            row.append((u[:, :rank]*s[:rank], v[:rank].copy()))
        parts.append(row)
    def apply(b):
        return np.vstack([sum(u@(v@bb) for (u, v), bb in zip(row, np.split(b, split))) for row in parts])
    return apply, sum(u.size+v.size for row in parts for u,v in row)


def main():
    k = 2*np.pi
    rng = np.random.default_rng(313)
    n = 384
    for width in (.7, 2., 12., 48.):
        center = np.array([0., 2*width, 0.])
        x, y = [(np.arange(n)+rng.random(n))/n-.5 for _ in range(2)]
        def strip(u):
            return np.column_stack([width*u, .04*np.cos(u*6), .05*np.sin(u*8)])
        x, y = strip(x)+center, strip(y)
        r = cdist(x, y)
        g = np.exp(-1j*k*r)/r
        b = rng.normal(size=(n, 48))+1j*rng.normal(size=(n, 48))
        truth = g@b
        for method in ['direct', 'svd', 'middle', 'diagonal']:
            if method == 'diagonal' and width>2.:
                continue
            for q in ((6, 10, 14, 18) if method=='diagonal' else (1,)):
                start = perf_counter()
                if method == 'diagonal':
                    u, v = diagonal(k, x, y, center, q)
                    apply, cost = lambda b: u@(v@b), u.size+v.size
                elif method == 'direct':
                    apply, cost = lambda b: g@b, g.size
                else:
                    apply, cost = block_svd(g, 1 if method=='svd' else 8, 1.e-5)
                ready = perf_counter()
                for _ in range(5):
                    field = apply(b)
                done = perf_counter()
                report(method, start, width=width, order=q, ratio=cost/g.size, prep_s=ready-start,
                       apply_s=(done-ready)/5, columns=b.shape[1],
                       relative_error=float(np.linalg.norm(field-truth)/np.linalg.norm(truth)))


if __name__ == '__main__':
    main()
