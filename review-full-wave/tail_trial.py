"""Coupled fields of the complete coated airframe. No symmetry reduction."""

import numpy as np

from coupled import ex, ey, ez, norm, track
from fuselage import body, inch, r0, slope

half = 0.197 * inch / 2
rt = 6.4 * inch


def xb(u):
    return (2 + 6 * u) * inch


def lean(u):
    return -(1.333 + 3 * u) / 3


def edge(r, u):
    return xb(u) + lean(u) * (r - 3.4 * inch)


def root(u, h):
    r = r0
    for _ in range(25):
        r = np.sqrt((r0 + slope * edge(r, u)) ** 2 - h * h)
    return r


def fin_axes():
    for a in [12, 102, 192, 282]:
        rad = ey * np.cos(np.radians(a)) + ez * np.sin(np.radians(a))
        yield rad, np.cross(ex, rad)


def quadrature(n):
    a, b = np.polynomial.legendre.leggauss(n)
    return (a + 1) / 2, b / 2


def add_fins(args, rows=21, degree=5, across=10, along=20, taper=0.025):
    test, w, src = args
    x = test[:, 0]
    keep = np.ones(len(w), bool)
    ftest = []
    fw = []
    extra = []
    for radial, side in fin_axes():
        dist = test[:, :3] @ radial
        mask = (
            (x >= edge(dist, 0))
            & (x <= edge(dist, 1))
            & (dist > 1.9 * inch)
            & (dist < rt)
            & (abs(test[:, :3] @ side) < half)
        )
        keep &= ~mask

        def add(x, r, h, t, b, weight, radial=radial, side=side):
            points = x[:, None] * ex + r[:, None] * radial + h[:, None] * side
            ftest.append(
                np.c_[points, np.tile(t, (len(x), 1)), np.tile(b, (len(x), 1))]
            )
            fw.append(weight / (2 * np.pi))

        # Both broad faces. The root follows the exact intersection with the tapered cylinder.
        u, wu = quadrature(across)
        v, wv = quadrature(along)
        a = root(u, half)
        r = (a[:, None] + (rt - a[:, None]) * v).ravel()
        width = edge(r, 1) - edge(r, 0)
        xx = edge(r, np.repeat(u, len(v)))
        area = (wu[:, None] * wv * (rt - a[:, None])).ravel() * width
        distance = np.minimum.reduce(
            [
                rt - r,
                r - np.repeat(a, len(v)),
                (xx - edge(r, 0)) / np.hypot(1, lean(0)),
                (edge(r, 1) - xx) / np.hypot(1, lean(1)),
            ]
        )
        for pm in [-1, 1]:
            add(
                xx,
                r,
                0 * r + pm * half,
                ex,
                pm * radial,
                area * np.minimum(1, distance / taper),
            )
        # Three finite-thickness outer walls.
        uh, wh = quadrature(3)
        h = (uh * 2 - 1) * half
        for j, pm in [(0, -1), (1, 1)]:
            rr = root(j, h)
            rr2 = (rr[:, None] + (rt - rr[:, None]) * v).ravel()
            tangent = norm(ex * lean(j) + radial)
            area = (
                2 * half * wh[:, None] * (rt - rr[:, None]) * wv
            ).ravel() * np.hypot(1, lean(j))
            add(
                edge(rr2, j), rr2, np.repeat(h, len(v)), tangent, pm * side, area * 0.35
            )
        tip = edge(rt, u)
        area = (
            2 * half * wh[:, None] * (tip * 0 + edge(rt, 1) - edge(rt, 0)) * wu
        ).ravel()
        add(
            np.tile(tip, len(h)),
            0 * area + rt,
            np.repeat(h, len(u)),
            ex,
            -side,
            area * 0.35,
        )
        # Chordwise electric and magnetic dipoles inside the finite-thickness slab.
        offset = half * 0.95
        for rr in np.linspace(root(0, 0) - half, rt - offset, rows):
            a = edge(rr, 0) + offset * np.hypot(1, lean(0))
            b = edge(rr, 1) - offset * np.hypot(1, lean(1))
            extra.append(
                track(
                    (a + b) * 0.5 * ex + rr * radial,
                    ex,
                    radial,
                    (b - a) * 0.5,
                    2,
                    degree,
                )
            )
        for j, pm in [(0, 1), (1, -1)]:
            r1 = root(j, 0) - half
            r2 = rt - offset
            c = (r1 + r2) / 2
            direction = norm(ex * lean(j) + radial)
            for distance in [0.5, 1.5]:
                x0 = edge(c, j) + pm * distance * half * np.hypot(1, lean(j))
                extra.append(
                    track(
                        x0 * ex + c * radial,
                        direction,
                        side,
                        (r2 - r1) * 0.5 * np.hypot(1, lean(j)),
                        2,
                        degree,
                    )
                )
    return (
        np.vstack([test[keep], *ftest]),
        np.hstack([w[keep], *fw]),
        np.vstack([src, extra]),
    )


def design(name):
    if name == "coarse":
        return add_fins(
            body(5, 0.145, 15, ng=6, nc=4, depth=0.24, ratio=0.115), 16, 5, 9, 16
        )
    if name == "middle":
        return add_fins(
            body(6, 0.115, 16, ng=7, nc=5, depth=0.28, ratio=0.10), 23, 6, 11, 22
        )
    if name == "fine":
        return add_fins(
            body(7, 0.098, 18, ng=8, nc=5, depth=0.28, ratio=0.085), 30, 7, 13, 30
        )
    raise ValueError(name)
