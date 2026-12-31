"""Quarter-surface generator from the nominal dimensions in issue 81. Inches."""

import triangle
from check import *
from scipy.spatial import cKDTree


def fill(p, h):
    # Planar constrained Delaunay with immutable perimeter nodes.
    p = np.array(p)
    seg = np.c_[np.arange(len(p)), np.roll(np.arange(len(p)), -1)]
    for i in range(12):
        out = triangle.triangulate(
            dict(vertices=p, segments=seg),
            "pQY" + (f"q24a{0.34 * h * h:.8f}" if not i else ""),
        )
        p = out["vertices"]
        t = out["triangles"]
        e = np.unique(
            np.sort(np.vstack([t[:, [j, j - 1]] for j in range(3)]), axis=1), axis=0
        )
        d = p[e]
        mid = d[np.linalg.norm(d[:, 1] - d[:, 0], axis=1) > h * 1.00001].mean(axis=1)
        if len(mid) == 0:
            return p, t
        p = np.vstack([p, mid])
    raise ValueError("edge limit")


def build(name, fr, side, local=1):
    L = c0 / fr / 1e9 / 0.0254
    h = L * side
    R = 3 if name == "canards" else 4
    # Meridional arc length from aft axis, over body, to front axis.
    if name == "rocket":
        x = np.linspace(72, 96, 601)
        d = (4**2 + 24**2) / 8
        line = np.c_[x, np.sqrt(d * d - (x - 72) ** 2) + R - d]
        start = [[0, 0], [0, 8 / 3], [10, R]]
        specs = [(2, 8, 0.667, 3.667, 3.4, 6.4, 0.197)] * 2
    else:
        a = np.linspace(0, pi / 2, 601)
        if name == "canards":
            line = np.c_[81 + 3 * np.sin(a), R * np.cos(a)]
            start = [[0, 0], [0, R]]
            specs = [[(1, 11, 7, 8, 25, 0.3), (66, 5, 2.5, 4, 35, 0.25)]] * 2
        else:
            line = np.c_[87 + 9 * np.sin(a), R * np.cos(a)]
            start = [[0, 0], [0, 2.8], [10, R]]
            specs = [
                [(11, 8, 5, 8, 25, 0.3), (46, 8, 6, 20, 5, 0.5)],
                [(11, 8, 5, 8, 25, 0.3)],
            ]
    line = np.vstack([start, line])
    s = np.r_[0, np.cumsum(la.norm(np.diff(line, axis=0), axis=1))]

    def xr(u):
        return np.interp(u, s, line[:, 0]), np.interp(u, s, line[:, 1])

    ts = []
    # Unroll the body, clipping out the fins along the two reflection planes.
    # Avoid collapsed triangles at the poles with two end fans.
    lo = min(0.6 * h, R * 0.4)
    hi = s[-1] - lo
    bottom = lo
    sides = []
    for w, spec in enumerate(specs):
        border = []

        def straight(x0, x1):
            for x in np.linspace(x0, x1, 1 + int(np.ceil((x1 - x0) / (0.87 * h))))[:-1]:
                border.append((x, 0))

        last = bottom
        for data in [spec] if name == "rocket" else spec:
            flat = name == "rocket"
            if flat:
                a, b, c, d, u, v, th = data

                def rim(r):
                    return np.array(
                        [
                            a + (c - a) * (r - u) / (v - u),
                            b + (d - b) * (r - u) / (v - u),
                        ]
                    )

                def high(r):
                    return th / 2

                r0 = (u + R) / 2
                for it in range(20):
                    r0 = 8 / 3 + rim(r0)[0] * (R - 8 / 3) / 10
                r1 = (u + R) / 2
                for it in range(20):
                    r1 = 8 / 3 + rim(r1)[1] * (R - 8 / 3) / 10
                base = np.array([r0, r1])
                tip = v
            else:
                back, root, end, span, sweep, th = data
                tip = R + span

                def rim(r):
                    b = back + root - (r - R) * np.tan(np.radians(sweep))
                    a = back + (r - R) / span * (
                        root - span * np.tan(np.radians(sweep)) - end
                    )
                    return a + (b - a) * np.array([0, 0.25, 0.75, 1.0])

                def high(r):
                    return (
                        th
                        / 2
                        * (
                            1
                            + (max(0.35, end / root) - 1)
                            * (r - 0.6 * R)
                            / (tip - 0.6 * R)
                        )
                    )

                base = np.full(4, float(R))

            def points(r):
                x = rim(r)
                height = high(r) * np.array([1, 1] if flat else [0, 1, 1, 0])
                return np.c_[x, np.full(len(x), r), height]

            inner = np.array([points(b)[j] for j, b in enumerate(base)])
            outer = points(tip)

            def steps(a, b, scale=1):
                return max(1, int(np.ceil(la.norm(b - a) / (0.87 * h * scale))))

            n = [steps(a, b, local) for a, b in zip(inner[:-1], inner[1:])]

            def segment(a, b, n):
                return np.linspace(a, b, n + 1)[:-1].tolist()

            rootline = []
            for j in range(len(n)):
                rootline += segment(inner[j], inner[j + 1], n[j])
            rootline.append(inner[-1])
            rootline = np.array(rootline)
            root_s = np.interp(
                rootline[:, 0], line[len(start) - 2 :, 0], s[len(start) - 2 :]
            )
            if not flat:
                root_s = s[len(start) - 1] + rootline[:, 0] - start[-1][0]
            root_t = np.arcsin(rootline[:, 2] / rootline[:, 1]) * R
            straight(last, root_s[0])
            if flat:
                border.append((root_s[0], 0))
            border += list(zip(root_s, root_t))
            last = root_s[-1]
            if not flat:
                border.pop()

            # Fin surfaces in axial and radial coordinates.
            def append(t):
                ts.extend(t if w == 0 else t[:, ::-1, :][:, :, [0, 2, 1]])

            def strip(q):
                for a, b in zip(q, q[1:]):
                    x, y = a.copy(), b.copy()
                    x[2] = y[2] = 0
                    for tri in [[x, y, b], [x, b, a]]:
                        if (
                            la.norm(np.cross(tri[1] - tri[0], tri[2] - tri[0]))
                            > 1.0e-11
                        ):
                            append(np.array([tri]))

            for j in range(len(n)):
                A, B = inner[j : j + 2]
                C, D = outer[j : j + 2]
                v0 = segment(A, B, n[j])
                v1 = segment(B, D, steps(B, D))
                v2 = segment(D, C, steps(C, D))
                v3 = segment(C, A, steps(C, A))
                path = v0 + v1 + v2 + v3
                p, t = fill(np.array(path)[:, :2], h * 0.999)
                z = np.interp(p[:, 1], [A[1], C[1]], [A[2], C[2]])
                if not flat:
                    b = back + root - (p[:, 1] - R) * np.tan(np.radians(sweep))
                    a = back + (p[:, 1] - R) / span * (
                        root - span * np.tan(np.radians(sweep)) - end
                    )
                    z = high(p[:, 1]) * np.clip(
                        np.minimum(b - p[:, 0], p[:, 0] - a) * 4 / (b - a), 0, 1
                    )
                q = np.c_[p, z]
                q[: len(path)] = path
                append(q[t])
                strip(np.array(v2 + [C]))
                if flat:
                    strip(np.array(v1 + [D]))
                    strip(np.array(v3 + [A]))
            # Match the two copies of the root exactly at the curved skin.
            sides.append((w, root_s, root_t, rootline))
        for x in list(s[len(start) : len(start) + 1]) + [hi]:
            straight(last, x)
            last = x
        border.append((hi, 0))
        if w == 0:
            first = border
        else:
            second = [(a, pi * R / 2 - b) for a, b in border]
    # Insert shoulder seams on the unrolled surface.
    for i in range(1, len(start)):
        for edge in [first, second]:
            a = list(np.array(edge)[:, 0])
            if s[i] not in a and bottom < s[i] < hi:
                edge.insert(np.searchsorted(a, s[i]), (s[i], edge[0][1]))
    m = max(3, int(np.ceil(pi * R / (2 * 0.87 * h))))

    def cross(a):
        return [(a, b) for b in np.linspace(0, pi * R / 2, m + 1)[1:-1]]

    path = first + cross(hi) + second[::-1] + cross(bottom)[::-1]
    p, t = fill(path, h)
    x, r = xr(p[:, 0])
    q = np.c_[x, r * np.cos(p[:, 1] / R), r * np.sin(p[:, 1] / R)]
    for w, ss, b, root in sides:
        dist, ind = cKDTree(p).query(np.c_[ss, b if not w else R * pi / 2 - b])
        assert dist.max() < 1e-7
        q[ind] = root[:, [0, 2, 1]] if w else root
    ts.extend(q[t[:, ::-1]])
    for pos, rev in [(bottom, True), (hi, False)]:
        v = q[np.where(abs(p[:, 0] - pos) < 1e-9)[0]]
        v = v[np.argsort(np.arctan2(v[:, 2], v[:, 1]))]
        origin = line[-1 if not rev else 0, 0]
        for a, b in zip(v, v[1:]):
            ts.append([[origin, 0, 0], b if rev else a, a if rev else b])
    t = np.round(np.array(ts) / L, 10)
    return np.concatenate(
        [t, t[:, ::-1] * [1, -1, 1], t[:, ::-1] * [1, 1, -1], t * [1, -1, -1]]
    )


if __name__ == "__main__":
    for name in ["canards", "straight", "rocket"]:
        for h in [0.3, 0.24, 0.2]:
            t = build(name, 3 if name == "rocket" else 1.5, h)
            print(name, h, t.shape)
            g = Mesh(t)
            print(g.n, g.L.max(), g.L.min(), g.area.min())
