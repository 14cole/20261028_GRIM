"""Project the reference matrix and independent RHS into mirror parities."""
from itertools import product
from time import perf_counter

import numpy as np
from scipy.linalg import solve
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix

from .reference import incidence, matrix, incident, C
from .metrics import report, score
from orchestration.checks.full_wave import bodies


def maps(t, a):
    # A flux points from the positive half to the negative one.
    c = np.repeat(t.mean(1), 3, 0)
    midpoint = abs(a.T) @ c/2
    direction = a.T @ c
    tree = cKDTree(midpoint)
    transforms = []
    for axis in range(3):
        sign = np.ones(3)
        sign[axis] = -1
        d, index = tree.query(midpoint*sign)
        if np.max(d)>1.e-12:
            raise ValueError("No mirror")
        parity = np.sign(np.sum(direction[index]*direction*sign, 1))
        transforms.append((index, parity))
    return transforms


def reduce_group(transforms, code):
    n = len(transforms[0][0])
    image, signs = [np.arange(n)], [np.ones(n)]
    for (index, parity), bit in zip(transforms, code):
        new = [sgn*parity[ids]*bit for sgn, ids in zip(signs, image)]
        image += [index[ids] for ids in image]
        signs += new
    base = np.amin(image, 0)
    reps = np.flatnonzero(base == np.arange(n))
    h = coo_matrix((np.array(signs)[:, reps].ravel(),
                    (np.array(image)[:, reps].ravel(), np.tile(np.arange(len(reps)), len(image)))),
                   shape=(n, len(reps))).tocsr()
    h.eliminate_zeros()
    lengths = np.sqrt(np.asarray(h.multiply(h).sum(0)).ravel())
    keep = lengths>0.
    return h[:, keep].multiply(1./lengths[keep]).tocsr()


def main():
    t = bodies.ball_mesh(.1, 2)
    a = incidence(t)
    k = 2e9*np.pi/C
    r, v, h = bodies.looks_of(np.arange(360.), np.zeros(360))
    b = a.T @ incident(t, k, np.vstack([r, r]), np.vstack([v, h]))
    z = matrix(t, k, order=6, far=4)
    transforms = maps(t, a)
    factor = -1j*k/(4*np.pi)
    ref = factor*np.sum(b*solve(z, b), axis=0)
    for order in range(4):
        start = perf_counter()
        f = np.zeros_like(ref)
        sizes = []
        for bits in product([-1, 1], repeat=order):
            p = reduce_group(transforms, bits)
            rhs = p.T @ b
            block = p.T @ z @ p
            sizes.append(len(block))
            f += factor*np.sum(rhs*solve(block, rhs), axis=0)
        report('mirrors', start, mirrors=order, sizes=sizes,
               storage_fraction=sum(s*s for s in sizes)/len(z)**2, **score(f, ref))


if __name__ == '__main__':
    main()
