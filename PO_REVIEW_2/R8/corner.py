"""Independent extruded, beveled inside corner fixture and two-reflection control. SI."""
import numpy as np

AZ = np.arange(20., 71., 2.5)
EL = np.array([0., 15.])
F = np.array([3., 5.])
WIDTH = .014
HEIGHT = .09
DROP = np.tan(np.radians(8.))
ARMS = ((.145, .026), (.107, .026))


def mesh(pitch, flip=False):
    # Build the top cap from a square elbow and two rectangular strips with tapered ends.
    # Extrude only exposed borders. All shared edges are conforming.
    w = WIDTH
    n = lambda length: max(1, round(length / pitch))
    sections = []
    for x0, x1 in zip(np.linspace(-w, 0, n(w) + 1)[:-1], np.linspace(-w, 0, n(w) + 1)[1:]):
        sections.append(np.array([[x0, -w], [x1, -w], [x1, 0], [x0, 0]]))
    for side, (a, c) in enumerate(ARMS):
        xs = np.r_[np.linspace(0., a-c, n(a-c)+1), np.linspace(a-c, a, n(c)+1)[1:]]
        ys = -DROP * np.maximum(xs - (a-c), 0)
        for x0, x1, y0, y1 in zip(xs, xs[1:], ys, ys[1:]):
            q = np.array([[x0, -w], [x1, -w], [x1, y1], [x0, y0]])
            sections.append(q[::-1, ::-1] if side else q)
    rects, boundary = [], {}
    for a, b, c, d in sections:
        left, right = np.linspace(a, d, n(w)+1), np.linspace(b, c, n(w)+1)
        for l, r, s, t in zip(left, right, right[1:], left[1:]):
            q = np.round([l, r, s, t], 13)
            for start, end in zip(q, np.roll(q, -1, axis=0)):
                u, v = tuple(start), tuple(end)
                if (v, u) in boundary:
                    del boundary[v, u]
                else:
                    assert (u, v) not in boundary
                    boundary[u, v] = True
            for sign in (-1, 1):
                rects.append(np.c_[q[::sign], np.full(4, sign * HEIGHT / 2)])
    zs = np.linspace(-HEIGHT/2, HEIGHT/2, n(HEIGHT)+1)
    for a, b in boundary:
        for z0, z1 in zip(zs, zs[1:]):
            rects.append([[*a, z0], [*b, z0], [*b, z1], [*a, z1]])
    idx = [[0, 1, 2], [0, 2, 3]] if not flip else [[1, 2, 3], [1, 3, 0]]
    tris = np.array(rects)[:, idx].reshape(-1, 3, 3)
    vol = (tris[:, 0] * np.cross(tris[:, 1], tris[:, 2])).sum() / 6
    exact = HEIGHT * (w*w + sum(a*w - c*c*DROP/2 for a, c in ARMS))
    assert abs(vol/exact - 1) < 1e-11
    return tris


def segments():
    for side, (a, c) in enumerate(ARMS):
        pts = np.array([[0, 0, 0], [a-c, 0, 0], [a, -c*DROP, 0]])
        n = np.array([[0, 1, 0], [DROP, 1, 0]])
        if side:
            pts, n = pts[:, [1, 0, 2]], n[:, [1, 0, 2]]
        for x, y, normal in zip(pts, pts[1:], n):
            yield side, x, y, normal / np.linalg.norm(normal)


def double(az, el, f, count):
    """Integrate the two-bounce current over the four sections, outside GRIM.

    Here the illuminated opposite face is visible and a convex arm cannot hit
    itself. Rear and outer cap reflections leave the corner. Top and bottom
    reflections leave along z. Remove rays passing above or below the second
    arm by clipping the illuminated height, and integrate along z analytically.
    """
    a, e = np.radians([az, el])
    d = np.array([np.cos(a)*np.cos(e), np.sin(a)*np.cos(e), np.sin(e)])
    h = np.array([-np.sin(a), np.cos(a), 0])
    pol = np.vstack((np.cross(h, d), h))
    k = 2*np.pi*f/.299792458
    u = (np.arange(count) + .5) / count
    field = np.zeros((len(k), 2), complex)
    for side, p0, p1, n in segments():
        incident = d @ n
        r = -d + 2 * incident * n
        ep = -pol + 2*np.outer(pol @ n, n)
        p = p0 + np.outer(u, p1 - p0)
        counted = np.zeros(count, bool)
        for other, q0, q1, m in segments():
            if side == other or r @ m >= 0:
                continue
            t = (q0 - p) @ m / (r @ m)
            q = p + np.outer(t, r)
            v = (q - q0) @ (q1-q0) / np.sum((q1-q0)**2)
            length = HEIGHT - abs(r[2]) * t
            hit = (t > 0) & (v >= 0) & (v < 1) & (length > 0)
            if not hit.any():
                continue
            assert not (hit & counted).any()
            counted |= hit
            # Mean z of the start and end sum to zero after clipping.
            path = (p[hit, :2] + q[hit, :2]) @ d[:2] - t[hit]
            size = length[hit]
            phase = np.exp(1j*np.outer(k, path)) * np.sinc(np.outer(k, size)*d[2]/np.pi)
            current = np.cross(m, np.cross(r, ep))
            weight = (pol * current).sum(axis=1) * incident / -(r @ m)
            field += np.outer(phase @ size, weight) * np.linalg.norm(p1-p0) / count
    return -1j * k[:, None] / (2*np.pi) * field


if __name__ == "__main__":
    for p in [1., .025, .012, .009, .007]:
        print(p, len(mesh(p)))
    print(double(45, 0, F, 4096))
