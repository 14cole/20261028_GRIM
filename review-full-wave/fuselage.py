"""Boundary points on the exact ogive, cone, base and barrel, in wavelengths."""

import numpy as np

from coupled import ex, ey, ez, norm, track
from solid_disk import samples
from traces import wave

inch = 0.0254 / wave
R = 4 * inch
A = 10 * inch
H = 72 * inch
L = 96 * inch
r0 = 8 / 3 * inch
slope = (R - r0) / A


def profile(x):
    a = (x - H).clip(0, 24 * inch)
    d = np.sqrt((74 * inch) ** 2 - a * a)
    r = np.where(x < A, r0 + slope * x, d - 70 * inch)
    dr = np.where(x < A, slope, -a / d)
    return r, dr


def body(m=6, spacing=0.145, n=17, ng=6, nc=4, seed=53, depth=0.21, ratio=None):
    def grid(breaks):
        u, v = np.polynomial.legendre.leggauss(ng)
        b = np.unique(breaks)
        h = np.diff(b)[:, None] / 2
        return (b[:-1, None] + h * (1 + u)).ravel(), (h * v).ravel()

    def spacing_nodes(l, h):
        return np.linspace(l, h, 1 + int(np.ceil((h - l) / (spacing * ng * 0.48))))

    p = 0.12 * 10.0 ** np.arange(-3, 1)
    q = 0.14 * 10.0 ** np.arange(-2, 1)
    x, wx = grid(
        np.r_[
            0,
            p,
            spacing_nodes(p[-1], A - q[-1]),
            A - q,
            A,
            A + q,
            spacing_nodes(A + q[-1], H),
            spacing_nodes(H, L - 0.3),
            L - 0.3,
            L - 0.15,
            L - 0.06,
            L - 0.02,
            L,
        ]
    )
    r, dr = profile(x)
    nr = 1 / np.sqrt(1 + dr * dr)
    d, wd = grid(np.r_[0, p, spacing_nodes(0.12, r0)])
    t = np.vstack([np.c_[r, x, nr, -dr * nr], np.c_[r0 - d, d * 0, d * 0, -1 + d * 0]])
    w = np.r_[
        wx
        * r
        / nr
        * np.minimum(1, x / 0.08)
        * np.minimum(1, abs(x - A) / 0.08) ** 0.25,
        wd * (r0 - d) * np.minimum(1, d / 0.08),
    ]
    test, wtest = samples(t, w, n, seed)
    src = []
    rng = np.random.default_rng(seed)

    def add(x, r, kind=0, degree=m):
        d = 0.003 * min(r, float(profile(np.asarray(x))[0]) - r, x, L - x)
        assert d > 0
        center = ex * x + d * rng.uniform(-1, 1, 3)
        e = norm(ey + ex * d / r * rng.uniform(-1, 1))
        v = norm(np.cross(e, ez + ex * d / r * rng.uniform(-1, 1)))
        src.append(track(center, e, np.cross(v, e), r, kind, degree))

    # Body source depth tapers continuously towards the pointed nose.
    a = np.linspace(0.13, H, 1 + int(np.ceil((H - 0.13) / spacing)))

    # Use even steps except where the taper requires a shorter one.
    b = []
    xx = H
    if ratio is None:
        while xx < L - 0.022:
            xx += min(spacing, (L - xx) * 0.155)
            b.append(xx)
    else:
        while xx < L - 0.0003:
            xx += min(spacing, (L - xx) * ratio)
            b.append(xx)
        sel = t[:, 1] <= H
        test, wtest = samples(t[sel], w[sel], n, seed)
        u, v = np.polynomial.legendre.leggauss(3)
        ends = np.r_[H, b, L]
        x = (ends[:-1, None] + np.diff(ends)[:, None] * (1 + u) / 2).ravel()
        r, dr = profile(x)
        nr = 1 / np.sqrt(1 + dr * dr)
        wx = (
            (np.diff(ends)[:, None] * v / 2).ravel()
            * r
            / nr
            * np.minimum(1, (L - x) / 0.18)
        )
        tt = np.c_[r, x, nr, -dr * nr]
        for j, (start, end, count) in enumerate(
            [(0, 0.055, 7), (0.055, 0.18, 11), (0.18, 0.32, 15), (0.32, 1.0, n)]
        ):
            sel = (r >= start) & (r < end)
            addt, addw = samples(tt[sel], wx[sel], count, seed + 320 + j)
            test = np.vstack([test, addt])
            wtest = np.r_[wtest, addw]
    for x0 in np.r_[a, b]:
        r = float(profile(np.asarray(x0))[0])
        rad = r - min(depth, (0.7 if ratio and x0 > H else 0.52) * r)
        add(x0, rad, 0, max(2, round(m * min(1, (r + 0.09) / R))))
    for d in np.geomspace(0.14, 0.14e-3, 3 * nc + 1):
        add(d, r0 - 0.82 * d)
        add(0.82 * d, r0 - d)
    for r in np.linspace(0.025, r0 - 0.15, 6):
        add(0.145, r)
        add(0.145, r, 1)
    for d in np.geomspace(0.17, 0.0017, nc * 2 + 1):
        add(A - 0.45 * d, R - d)
        add(A + 0.45 * d, R - d)
    return test, wtest, np.array(src)
