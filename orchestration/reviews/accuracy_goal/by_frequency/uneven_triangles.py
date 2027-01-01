"""uneven_triangles.py scan FOLDER GHZ[,GHZ…] METHOD[,METHOD…] EDGES[,EDGES…]
uneven_triangles.py rounded MESH.npy[,MESH.npy…] GHZ [TIMES]

Why do triangles that lie in even rows do better than irregular ones of the same size? Physical optics by itself on the
round body of round_po.py: the lit side only, no edges, no bounces, nothing of GRIM. It runs in seconds.

"scan" reads FOLDER/METHOD/body_EDGES.npy (made by "round_po.py mesh FOLDER/METHOD EDGES size=… smallest=.1
method=METHOD") and compares every half degree from the nose to the tail with the same sum over the true shape.
"rounded" cuts each triangle of a mesh in four, TIMES times, and puts the new points on the curve that the normals at
the corners of the mesh tell. Nothing of the true shape goes into that.
"""
import math
import pathlib
import sys

import numpy as np

WIDE, LONG, TIP = 4.0, 24.0, 96.0                                   # as in round_po.py, in
ARC = (WIDE * WIDE + LONG * LONG) / (2 * WIDE)
INCH = 0.0254
ASPECTS = np.arange(0, 180.01, 0.5)                                  # degrees from the nose


def radius(z):
    nose = WIDE - ARC + np.sqrt(np.maximum(ARC ** 2 - np.maximum(z - (TIP - LONG), 0) ** 2, 0))
    return np.where(z > TIP - LONG, nose, np.where(z > 10, WIDE, 8 / 3 + (WIDE - 8 / 3) * z / 10))


def mean_wave(a, b, c):
    """Mean of exp(j phase) over a triangle whose corners have these phases."""
    a, b, c = np.sort(np.stack([a, b, c]), axis=0)

    def g(x):
        small = np.abs(x) < 1e-4
        return np.where(small, 1 + 0.5j * x - x * x / 6, (np.exp(1j * x) - 1) / np.where(small, 1, 1j * x))

    u, v = b - a, c - a
    near = np.abs(v - u) < 1e-3
    return np.exp(1j * a) * 2 / 1j * np.where(
        near, (g(u + 1e-3) - g(u - 1e-3)) / 2e-3, (g(v) - g(u)) / np.where(near, 1, v - u))


def field(t, ghz, aspects):
    """Field of the lit triangles in meters at these degrees from the nose."""
    k = 2 * math.pi * ghz * 1e9 / 299792458 * INCH
    normal = 0.5 * np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    found = []
    for angle in np.radians(aspects):
        look = np.array([math.sin(angle), 0, math.cos(angle)])
        toward = normal @ look
        lit = toward > 0
        found.append((toward[lit] * mean_wave(*(2 * k * (t[lit] @ look)).T)).sum())
    return np.array(found) * k / (2 * math.pi) * INCH


def level(found):
    return 20 * np.log10(np.maximum(np.abs(found), 1e-12)) + 10 * math.log10(4 * math.pi)


def true_shape(around=360, along=0.25):
    """The same body in narrow strips whose corners lie on the true shape."""
    z = np.concatenate([np.linspace(0, 10, int(10 / along) + 1), np.linspace(10, TIP - LONG, int(62 / along) + 1)[1:],
                        np.linspace(TIP - LONG, TIP, int(LONG / along) + 1)[1:]])
    r = radius(z)
    r[-1] = 0
    turn = 2 * np.pi * np.arange(around + 1) / around
    ring = np.stack([np.outer(r, np.cos(turn)), np.outer(r, np.sin(turn)), np.repeat(z[:, None], around + 1, 1)], axis=2)
    a, b, c, d = ring[:-1, :-1], ring[:-1, 1:], ring[1:, :-1], ring[1:, 1:]
    end = np.stack([0 * ring[0, 1:], ring[0, 1:], ring[0, :-1]], axis=1)
    return np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([b, d, c], 2).reshape(-1, 3, 3), end])


def right_field(folder, ghz):
    """The field of the true shape, kept in the folder as it takes half a minute."""
    kept = folder / f"true_shape_{ghz:g}.npy"
    if not kept.exists():
        np.save(kept, field(true_shape(), ghz, ASPECTS))
    return np.load(kept)


def outward(t):
    return t if np.einsum("ij,ij->", t[:, 0], np.cross(t[:, 1], t[:, 2])) > 0 else t[:, ::-1]


def normals(t):
    """Normal at each corner, the mean of the triangles around it by their angles there. The flat end is apart."""
    _, at = np.unique(np.round(t.reshape(-1, 3) * 1e6).astype(np.int64), axis=0, return_inverse=True)
    normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    at = at.reshape(-1, 3) * 2 + (normal[:, 2] < -0.99)[:, None]
    ahead, back = np.roll(t, -1, axis=1) - t, np.roll(t, 1, axis=1) - t
    angle = np.arctan2(np.linalg.norm(np.cross(ahead, back), axis=2), (ahead * back).sum(axis=2))
    total = np.stack([np.bincount(at.ravel(), (angle * normal[:, None, i]).ravel()) for i in range(3)], axis=1)
    return (total / np.maximum(np.linalg.norm(total, axis=1), 1e-30)[:, None])[at]


def cut(t, ends):
    """Each triangle in four, with the middles of its sides on the curve between the normals at their ends."""
    unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=2), 1e-30)[..., None]
    way, then = np.roll(t, -1, axis=1) - t, np.roll(ends, -1, axis=1)
    rise = ((then - ends) * way).sum(axis=2) / 8
    middle = t + way / 2 + rise[..., None] * unit(ends + then)
    lean = 2 * (way * (ends + then)).sum(axis=2) / np.maximum((way * way).sum(axis=2), 1e-30)
    across = unit(ends + then - lean[..., None] * way)
    pieces = lambda c, m: np.concatenate([np.stack(each, axis=1) for each in (
        (c[:, 0], m[:, 0], m[:, 2]), (m[:, 0], c[:, 1], m[:, 1]), (m[:, 2], m[:, 1], c[:, 2]), (m[:, 0], m[:, 1], m[:, 2]))])
    return pieces(t, middle), pieces(ends, across)


def say(what, found, right):
    strong = level(right) > -40
    off = np.abs(level(found) - level(right))[strong]
    print(f"{what}: {100 * (off < 3).mean():5.1f}% within 3 dB, {100 * (off < 1).mean():5.1f}% within 1, most "
          f"{off.max():4.1f} dB; the error by itself has a median of {np.median(level(found - right)):5.1f} dBsm", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "scan":
        for ghz in map(float, sys.argv[3].split(",")):
            right = right_field(pathlib.Path(sys.argv[2]), ghz)
            for method in sys.argv[4].split(","):
                for edges in sys.argv[5].split(","):
                    t = outward(np.load(pathlib.Path(sys.argv[2]) / method / f"body_{edges}.npy"))
                    say(f"{ghz:4g} GHz, {method:8s} {edges:>3s} edges, {len(t):7,} triangles",
                        field(t, ghz, ASPECTS), right)
    else:
        ghz = float(sys.argv[3])
        for path in map(pathlib.Path, sys.argv[2].split(",")):
            right = right_field(path.parent, ghz)
            t = outward(np.load(path))
            ends = normals(t)
            for time in range(int(sys.argv[4]) + 1 if len(sys.argv) > 4 else 2):
                if time:
                    t, ends = cut(t, ends)
                say(f"{path.parent.name}/{path.stem}, {ghz:g} GHz, cut {time} times, {len(t):7,} triangles",
                    field(t, ghz, ASPECTS), right)
