"""New pair fixtures for PR 11: orientation, translation, lossy media, electrical-length cutoff.
  python pairs2.py results/fixtures2.npz       (reference and shipping runs use ../guard-review/pairs.py on this file)"""
import sys
import numpy as np
sys.path.insert(0, "../guard-review")
from pairs import normal_of

U = {0: 1.0 + 0j, 1: (1 - 0.1j) / abs(1 - 0.1j), 2: (1 - 0.5j) / abs(1 - 0.5j), 3: (1 - 1j) / abs(1 - 1j)}


def pair(rng, shape, L, ratio, gap, h, tilt, T, rev_in, rev_out, obs_outer):
    inner = np.array([[0., 0.], [L, 0.]])
    start = np.array([L * (1 + gap), h * L]) if shape == "end" else np.array([rng.uniform(0.0, 1.0 - ratio) * L if ratio < 1 else 0.0, h * L])
    outer = np.array([start, start + ratio * L * np.array([np.cos(tilt), np.sin(tilt)])])
    a = rng.uniform(0, 2 * np.pi); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); d = rng.uniform(0, 2 * np.pi)
    shift = T * L * np.array([np.cos(d), np.sin(d)]); inner, outer = inner @ R.T + shift, outer @ R.T + shift
    if rev_in: inner = inner[::-1]
    if rev_out: outer = outer[::-1]
    return ((outer, inner) if obs_outer else (inner, outer)), np.rad2deg(a)


def main(path):
    rng = np.random.default_rng(20261202); rows = []
    def add(family, kl, d, loss, deriv, degree, shape, L, ratio, gap, h, tilt, T):
        rev_in, rev_out, obs_outer = (bool(rng.integers(2)) for _ in range(3))
        (obs, src), ang = pair(rng, shape, L, ratio, gap, h, tilt, T, rev_in, rev_out, obs_outer)
        Llong = max(np.linalg.norm(obs[1] - obs[0]), np.linalg.norm(src[1] - src[0])); k = U[loss] * (kl * (1 + d) / Llong)
        rows.append(dict(family=family, shape=shape, L=L, ratio=ratio, gap=gap, h=h, tilt=tilt, T=T, angle=ang, reverse=rev_in, rev_out=rev_out, obs_outer=obs_outer,
                         kL=float(Llong) * abs(k), lossy=loss, deriv_obs=deriv, degree=degree, o0=obs[0], o1=obs[1], s0=src[0], s1=src[1], on=normal_of(obs), sn=normal_of(src),
                         k=complex(k), delta=d, expect_refuse=bool(float(Llong) * abs(k) > 3.0)))
    draw = lambda: (str(rng.choice(["end", "face"])), float(rng.choice([1e-4, 1e-2, 1.0, 1e2])), float(rng.choice([0.2, 0.5, 0.9, 1.0])), float(rng.choice([1e-2, 1e-3, 1e-4])),
                    float(rng.choice([1e-7, 1e-5, 1e-3, 0.03])), float(rng.choice([0, 1e-5, 1e-3])), float(rng.choice([0, 1e3, 1e6])))
    for _ in range(640):
        shape, L, ratio, gap, h, tilt, T = draw()
        if shape == "face": tilt = abs(tilt)                                  # faces open, never cross
        add("orient", float(rng.choice([0.5, 2.0, 2.9, 3.0])), 0.0, int(rng.integers(4)), bool(rng.integers(2)), int(rng.choice([1, 3])), shape, L, ratio, gap, h, tilt, T)
        if rows[-1]["kL"] > 2.95: rows.pop(); add("orient", 3.0, -1e-12, int(rng.integers(4)), bool(rng.integers(2)), int(rng.choice([1, 3])), shape, L, ratio, gap, h, tilt, T)
    eps = np.finfo(float).eps
    for d in (-1e-3, -1e-12, -2 * eps, 0.0, 2 * eps, 1e-12, 1e-3, 9.0):
        for j in range(15):
            shape, L, ratio, gap, h, tilt, T = draw()
            add("cutoff", 3.0, d, j % 4, bool(j % 2), 3, shape, L, ratio, gap, max(h, 1e-3), abs(tilt), T)
    keys = rows[0].keys(); np.savez(path, **{key: np.array([r[key] for r in rows]) for key in keys})
    r = np.array([x["expect_refuse"] for x in rows]); print(len(rows), "pairs;", int(r.sum()), "expected to refuse on electrical length")


main(sys.argv[1])
