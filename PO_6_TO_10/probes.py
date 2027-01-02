"""Analytic shapes in mm. Run from the repository with . and tools/GHOST on PYTHONPATH."""

import numpy as np

from GRIM_Backend.po.calculation import mesh_estimate as po
from GRIM_Backend.po.calculation import round_body as rb


def lathe(line, n=48, phase=0, shift=0):
    a = (np.arange(n) + phase + shift * (np.arange(len(line))[:, None] % 2)) * 2 * np.pi / n
    r, x = np.asarray(line, float).T[:, :, None]
    p = np.stack([x + 0 * a, r * np.cos(a), r * np.sin(a)], -1)
    return strips(p)


def strips(p):
    a, b = p[:-1], p[1:]
    c, d = np.roll(b, -1, 1), np.roll(a, -1, 1)
    t = np.concatenate([np.stack([a, b, c], 2), np.stack([a, c, d], 2)]).reshape(-1, 3, 3)
    return t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-9]


def tube(r, x, y):
    return [(0, x), (r, x), (r, y), (0, y)]


def wing(x, span, thick=6, z=0, rounded=0, divisions=1):
    if rounded:
        a = np.linspace(-np.pi / 2, np.pi / 2, rounded + 1)
        profile = [
            (x[0], -thick / 2),
            *zip(x[1] + thick / 2 * np.cos(a), thick / 2 * np.sin(a)),
            (x[0], thick / 2),
        ]
    else:
        profile = [(x[0], -thick / 2), (x[1], -thick / 2), (x[1], thick / 2), (x[0], thick / 2)]
    p = np.array([[(u, y, z + v) for u, v in profile] for y in np.linspace(*span, divisions + 1)])
    ends = [
        p[i, j]
        for i in (0, -1)
        for k in range(1, len(profile) - 1)
        for j in [[0, k, k + 1] if i == 0 else [0, k + 1, k]]
    ]
    return np.concatenate([strips(p), ends])


def check(name, mesh, unit=1, offset=(0, 0, 0), detail=False):
    t = (mesh + offset) / unit
    try:
        b = rb.find_round_body(t)
    except rb.PartsApart as e:
        print(name, str(e))
        return
    if b is None:
        print(name, "none")
        return
    line = b.outline * unit
    print(
        name,
        len(t),
        "axis",
        b.axis.round(6),
        "foot",
        (b.foot * unit).round(5),
        "shown",
        round(b.shown, 5),
        "max r",
        round(max(line[:, 0]), 4),
    )
    if detail:
        print(line.round(4).tolist())
    return b


def joins():
    for d in [0.6, 1.5, 3, 7, 15]:
        for sign in [1, -1]:
            nose = [(0, 1000), (45, 910), (80 + d, 770), (80 + d, 705), (0, 705)]
            lines = [tube(80, 740, 0), nose]
            if sign == -1:
                lines = [[(r, 1000 - x) for r, x in reversed(l)] for l in lines]
            check(
                ("cap", sign, d),
                np.concatenate([lathe(l, phase=i * 0.28) for i, l in enumerate(lines)]),
                detail=True,
            )
    for w in [10, 60, 110, 260]:
        collar = [(72, 500 + w), (100, 500 + w), (100, 500), (72, 500), (72, 500 + w)]
        check(
            ("collar", w),
            np.concatenate([lathe(tube(80, 1000, 0)), lathe(collar, phase=0.2)]),
            detail=True,
        )
    for w in [5, 30, 180, 300]:
        check(
            ("three", w),
            np.concatenate(
                [
                    lathe(l, phase=0.2 * i)
                    for i, l in enumerate(
                        [tube(80, 1000, 0), tube(85, 800, 400), tube(90, 400 + w, 200)]
                    )
                ]
            ),
            detail=True,
        )


def fins():
    from scipy.spatial.transform import Rotation

    for fine in [False, True]:
        line = [(0, 2100), (40, 2050), (90, 1840), (90, 1800)]
        line += [(90, x) for x in np.linspace(1800, 200, 281 if fine else 2)[1:]]
        line += [(100, 200), (110, 60), (65, 0), (0, 0)]
        base = lathe(line, 120 if fine else 48)
        for n in [0, 1, 2, 3, 4, 6]:
            t = [base]
            if not n:
                t += [wing([920, 1540], [-900, 830], 14, 34)]
            for j in range(n):
                m = wing(
                    [250, 740],
                    [65, 700 - ((j * 91) % 300 if n < 4 else 0)],
                    10,
                    divisions=101 if fine else 1,
                )
                t.append(m @ Rotation.from_rotvec([0.2 + 2 * np.pi * j / n, 0, 0]).as_matrix())
            for unit in [1, 304.8] if not fine else [1]:
                check((fine, n, unit), np.concatenate(t), unit, (0, 253, -122))


def edges():
    for n in [0, 8, 24]:
        for y in [0, 215]:
            for k in [1, 40]:
                plate = wing([-120, 120], [-600, 600], 6, rounded=n, divisions=k)
                post = wing([80, 160], [y - 60, y + 60], 90)
                mesh = po.MeshBody(po.MeshShape(np.concatenate([plate, post]) * 0.001), bounces=1)
                for f in [6, 10]:
                    e = mesh.edges_at([f])
                    front = (
                        (e.middle[:, 0] > 0.119) & (e.middle[:, 0] < 0.124) & (abs(e.along[:, 1]) > 0.99)
                    )
                    print(
                        "edge",
                        n,
                        y,
                        k,
                        f,
                        np.sum(e.length[front] * (e.share[front] @ e.rungs)[:, 0]) * 1000,
                    )


def creases():
    for shift in [0, 0.26, 0.5, 0.82, 1.1]:
        line = [(0, 1000), *[(75, x) for x in np.linspace(1000, 0, 101)], (0, 0)]
        t = lathe(line, 72, shift=shift) * 0.001
        b = rb.find_round_body(t)
        if b is None:
            print("no body", shift)
            continue
        s = po.MeshShape(t)
        e = po.MeshBody(s, bounces=1).edges_at([6])
        real = po._real_edges(e, b, s.triangles)
        print(
            "skin",
            shift,
            b.sides,
            "interior before, after",
            *[
                np.count_nonzero((ee.middle[:, 0] > 0.001) & (ee.middle[:, 0] < 0.999))
                for ee in (e, real)
            ],
        )


def sleeve(grooves=3, n=24):
    # An annular sleeve with V grooves cut into its outside.
    line = [(70, 800), (90, 800)]
    for x in np.linspace(700, 300, grooves):
        line.extend([(90, x + 60), (75, x), (90, x - 60)])
    line.extend([(90, 200), (70, 200), (70, 800)])
    check(
        ("sleeve", grooves, n),
        np.concatenate([lathe(tube(80, 1000, 0), n), lathe(line, n, phase=0.1)]),
        detail=True,
    )


def grazing():
    # Reflection in the xy plane preserves both co-polar returns in this plane.
    a = np.deg2rad(np.arange(0, 181, 3))
    looks = np.array([np.cos(a), np.sin(a), a * 0]).T
    for n in [0, 8, 12]:
        t = (
            np.concatenate(
                [wing([-120, 120], [-600, 600], 6, rounded=n), wing([-150, 160], [-90, 50], 80, 32)]
            )
            * 0.001
        )
        for flip in [False, True]:
            m = po.MeshBody(po.MeshShape(t[:, ::-1] * [1, 1, -1] if flip else t), bounces=1)
            r = m.fields(looks, [6, 10], workers=1)[:, :, :2]
            if not flip:
                before = r
            else:
                delta = abs(20 * np.log10(abs(r / before)))
                i = np.unravel_index(delta.argmax(), delta.shape)
                print(n, i, delta[i], before[i], r[i])


def contact():
    # Right triangle has the vertex (4,0,0) farthest from the centroid.
    # An upright sheet touches that vertex only. A radial displacement separates it.
    from types import SimpleNamespace

    from ghost_backend.geometry.occlusion import Occluder
    from scipy.spatial.transform import Rotation

    for gap in [0, 0.001]:
        p = np.array(
            [[[0.0, 0, 0], [4, 0, 0], [0, 3, 0]], [[4.0 + gap, 0, 0], [5, 0, 0], [4.0 + gap, 0, 2]]]
        )
        count = 0
        for i in range(12):
            t = p @ Rotation.random(random_state=i).as_matrix() + [11, -35, 10]
            a = SimpleNamespace(triangles=t)
            model = SimpleNamespace(shape=a, occluder=Occluder(t))
            n = np.cross(t[0, 1] - t[0, 0], t[0, 2] - t[0, 0]) / 12
            count += int(po._Bounces._at_joint(model, t[:1], n[None], None)[0])
        print("contact", gap, count)


def irregular():
    for n in [32, 60, 72]:
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        rng = np.random.default_rng(41)
        a = a[None, :] + rng.uniform(-0.46, 0.46, (21, n)) * 2 * np.pi / n
        x = np.linspace(200, 0, 21)[:, None] + 0 * a
        p = np.stack([x, 75 * np.cos(a), 75 * np.sin(a)], axis=2)
        t = strips(np.concatenate([p[:1] * [1, 0, 0], p, p[-1:] * [1, 0, 0]])) * 0.001
        b = rb.find_round_body(t)
        m = po.MeshShape(t)
        e = po.MeshBody(m, bounces=1).edges_at([6, 10])
        real = po._real_edges(e, b, m.triangles)
        for edges in [e, real]:
            interior = (edges.middle[:, 0] > 0.0001) & (edges.middle[:, 0] < 0.1999)
            print(
                n,
                "interior",
                interior.sum(),
                "rims",
                (~interior).sum(),
                "rim length",
                edges.length[~interior].sum(),
            )


if __name__ == "__main__":
    sleeve(3)
    sleeve(2)
    sleeve(3, 72)
    joins()
    fins()
    edges()
    grazing()
    contact()
    creases()
    irregular()
