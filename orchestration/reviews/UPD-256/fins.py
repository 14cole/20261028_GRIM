"""Helpers for the checks of the double reflection between two fins: meshes, and the double reflection by currents (iterated physical optics), written for this review, not part of GRIM."""
import numpy as np


def refined(t, longest):
    """Every side longer than ``longest`` cut in two, until there is none; neighbors stay joined."""
    points, corner = np.unique(np.round(t.reshape(-1, 3), 9), axis=0, return_inverse=True)
    corner = corner.reshape(-1, 3)
    while True:
        side = np.sort(np.stack([corner, corner[:, [1, 2, 0]]], axis=2), axis=2)                     # from corner i to i + 1
        pairs, which = np.unique(side.reshape(-1, 2), axis=0, return_inverse=True)
        which = which.reshape(-1, 3)
        length = np.linalg.norm(points[pairs[:, 0]] - points[pairs[:, 1]], axis=1)
        # The longest side of a triangle goes first, which keeps the triangles from getting thin.
        cut = np.zeros(len(pairs), bool)
        longest_side = np.argmax(length[which], axis=1)
        chosen = which[np.arange(len(which)), longest_side]
        cut[chosen[length[chosen] > longest]] = True
        if not cut.any():
            return points[corner]
        number = np.full(len(pairs), -1)
        number[cut] = len(points) + np.arange(cut.sum())
        points = np.concatenate([points, .5 * (points[pairs[cut, 0]] + points[pairs[cut, 1]])])
        rows = np.arange(len(corner))[:, None]
        turn = (longest_side[:, None] + np.arange(3)) % 3
        c, mid = corner[rows, turn], number[which[rows, turn]]
        a, b, d = c.T
        p, q, r = mid.T                                                                               # on a-b, b-d and d-a
        new = []

        def take(some, *triangles):
            new.extend(np.stack([one[some] for one in each], axis=1) for each in triangles)
        whole = p < 0
        take(whole & (q < 0) & (r < 0), (a, b, d))
        take(whole & (q >= 0) & (r < 0), (a, b, q), (a, q, d))
        take(whole & (q < 0) & (r >= 0), (a, b, r), (r, b, d))
        take(whole & (q >= 0) & (r >= 0), (a, b, q), (a, q, r), (r, q, d))
        take(~whole & (q < 0), (p, b, d))
        take(~whole & (q >= 0), (p, b, q), (p, q, d))
        take(~whole & (r < 0), (a, p, d))
        take(~whole & (r >= 0), (a, p, r), (r, p, d))
        corner = np.concatenate(new)


def closed(t):
    """A lid on every opening, such as where a fin stands on the body."""
    points, corner = np.unique(np.round(t.reshape(-1, 3), 9), axis=0, return_inverse=True)
    corner = corner.reshape(-1, 3)
    sides = np.stack([corner, corner[:, [1, 2, 0]]], axis=2).reshape(-1, 2)
    known = {tuple(side) for side in sides}
    follows = {b: a for a, b in known if (b, a) not in known}                                         # the other way around
    lids = []
    while follows:
        ring = [next(iter(follows))]
        while ring[-1] in follows:
            ring.append(follows.pop(ring[-1]))
        ring = points[ring[:-1]]
        lids += [(ring.mean(axis=0), a, b) for a, b in zip(ring, np.roll(ring, -1, axis=0))]
    return np.concatenate([t, np.array(lids).reshape(-1, 3, 3)])


def beveled_fin(chord, span, half, bevel_deg, inner, sweep_front=0., sweep_rear=0.):
    """A fin in the plane of the first and third axis: span along the first from ``inner`` on, chord along the third.
    Flat, with bevels at the front and rear edge; the sweeps say how far these edges go back (front) and forward (rear) over the span."""
    wide = half / np.tan(np.radians(bevel_deg))
    outline = lambda s: [(sweep_front * s, 0.), (sweep_front * s + wide, half), (chord - sweep_rear * s - wide, half), (chord - sweep_rear * s, 0.),
                         (chord - sweep_rear * s - wide, -half), (sweep_front * s + wide, -half)]
    root, tip = (np.array([(inner + s * span, thick, along) for along, thick in outline(s)]) for s in (0., 1.))
    parts = []
    for i in range(6):
        j = (i + 1) % 6
        parts += [(root[i], root[j], tip[j]), (root[i], tip[j], tip[i])]
    for end in (root, tip):
        parts += [(end[0], end[i], end[i + 1]) for i in range(1, 5)]
    t = np.array(parts)
    normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    out = np.einsum('ij,ij->i', normal, t.mean(axis=1) - np.concatenate([root, tip]).mean(axis=0)) < 0
    t[out] = t[out][:, ::-1]
    return t


def by_currents(first, second, looks, v, h, ghz, per=6, both=True):
    """The double reflection from ``first`` to ``second`` and back the other way, fields (look, VV HH) as GRIM's.

    Physical-optics currents on the lit triangles of one body radiate, near field and all, to those of the other, whose physical-optics currents radiate to the radar.
    So the first reflection spreads as a wave does, and not in straight tubes. Nothing hides the bodies from the radar or from each other but their own backs.
    ``both=False`` takes one way only, doubled: the same by reciprocity but for what the ends of the fins do."""
    k = 2 * np.pi * ghz / .299792458

    def pieces(t):
        t = refined(t, 2 * np.pi / k / per)
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) / 2
        area = np.linalg.norm(n, axis=1)
        return t.mean(axis=1), n / area[:, None], area
    bodies = [pieces(t) for t in (first, second)]
    out = np.zeros((len(looks), 2), complex)
    for (here, normal, area), (there, plane, size) in ((bodies, bodies[::-1]) if both else (bodies,)):
        lit, there_lit = normal @ looks.T > 0, plane @ looks.T > 0                                    # (triangle, look)
        # Only faces that a look lights and that see one another count.
        use = lit.any(axis=1)
        here, normal, area, lit = here[use], normal[use], area[use], lit[use]
        use = there_lit.any(axis=1)
        there, plane, size, there_lit = there[use], plane[use], size[use], there_lit[use]
        phase = (np.exp(1j * k * here @ looks.T) * lit * area[:, None]).astype(np.complex64)
        back = np.exp(1j * k * there @ looks.T) * there_lit * size[:, None]
        currents = []
        for unit in (v, h):
            magnetic = np.cross(-looks, unit)                                                         # of the incident wave, times the impedance of space
            j = 2 * np.cross(normal[:, None], magnetic[None])                                         # (triangle, look, 3)
            currents.append([j[:, :, i].astype(np.float32) * phase for i in range(3)])
        for begin in range(0, len(there), 400):
            some = slice(begin, begin + 400)
            way = there[some, None] - here[None]
            far = np.linalg.norm(way, axis=2)
            way /= far[:, :, None]
            seen = (np.einsum('abi,bi->ab', way, normal) > 1e-9) & (np.einsum('abi,ai->ab', way, plane[some]) < -1e-9)
            use = seen.any(axis=0)
            if not use.any():
                continue
            way, far, seen = way[:, use], far[:, use], seen[:, use]
            g = np.where(seen, (1j * k + 1 / far) * np.exp(-1j * k * far) / (4 * np.pi * far), 0.)
            gx, gy, gz = ((g * way[:, :, i]).astype(np.complex64) for i in range(3))
            for number, (unit, j) in enumerate(zip((v, h), currents)):
                jx, jy, jz = (one[use] for one in j)
                field = np.stack([gz @ jy - gy @ jz, gx @ jz - gz @ jx, gy @ jx - gx @ jy], axis=2)   # J x R
                again = 2 * np.cross(plane[some][:, None], field)
                out[:, number] += np.einsum('ali,li,al->l', again, unit, back[some])
    return (1 if both else 2) * -1j * k / (4 * np.pi) * out
