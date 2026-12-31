"""Test sites and source geometry for the finite sharp disk."""

import numpy as np

from coupled import ex, ey, ez, norm, track
from outgoing import disk as layout


def samples(profile, w, n, seed=81):
    rng = np.random.default_rng(seed)
    # Stagger every row around the perimeter, with independent nonuniform point offsets.
    p = (
        (
            np.arange(n)[None, :]
            + rng.uniform(0, 1, (len(w), 1))
            + rng.uniform(-0.045, 0.045, (len(w), n))
        )
        * 2
        * np.pi
        / n
    )
    r, x, nr, nx = profile.T
    d = np.stack([0 * p, np.cos(p), np.sin(p)], axis=2)
    f = np.stack([0 * p, -np.sin(p), np.cos(p)], axis=2)
    X = x[:, None, None] * ex + r[:, None, None] * d
    T = nx[:, None, None] * d - nr[:, None, None] * ex
    return np.concatenate([X, T, f], axis=2).reshape(-1, 9), np.repeat(w / n, n)


def design(m=5, n=16, seed=81, perturb=0.002, opt=(16, 4, 5, 0.065, 0.8, 7)):
    t, w, s = layout(*opt)
    test, w = samples(t, w, n, seed)
    rng = np.random.default_rng(seed)
    src = []
    for r, x, kind in s:
        delta = perturb * min(0.58 - r, 0.09 - abs(x), r)
        center = x * ex + delta * rng.uniform(-1, 1, 3)
        e = norm(ey + ex * delta / r * rng.uniform(-1, 1))
        axis = norm(np.cross(e, ez + ex * delta / r * rng.uniform(-1, 1)))
        src.append(track(center, e, np.cross(axis, e), r, kind, m))
    return test, w, np.array(src)
