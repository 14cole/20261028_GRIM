"""Closed solids that share a face or run through each other: does the estimate follow the outside?

    touching_solids.py CHECKOUT

A mirrored half of a body and a pylon that stands on a hull, as CAD programs write them: the shared face is drawn once by each solid. A
wing that runs through a hull. Compared with the same body as one solid. And sheets drawn from both sides that must stay, because they
can be seen: a wall across a duct. Compared with the same wall drawn as a plate 1 mm thick. Half a minute.
"""
import sys
from pathlib import Path

root = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(root / "tools/GHOST"), str(root)]
import numpy as np

from ghost_backend.assembly.mesh_estimate import MeshBody, MeshShape
from ghost_backend.geometry.frames import to_axis_frame


def gridded(xs, ys, zs):
    """A closed box with corners at every one of the places, normals outward."""
    faces = []
    for axis, (us, vs) in ((2, (xs, ys)), (0, (ys, zs)), (1, (zs, xs))):
        ends = (xs, ys, zs)[axis]
        for at, outward in ((ends[0], False), (ends[-1], True)):
            for a, b in zip(us, us[1:]):
                for c, d in zip(vs, vs[1:]):
                    quad = [(a, c), (b, c), (b, d), (a, d)]
                    points = np.array([np.roll([u, v, at], axis + 1) for u, v in quad], float)
                    for t in ((0, 1, 2), (0, 2, 3)):
                        faces.append(points[list(t)] if outward else points[list(t)][::-1])
    faces = np.array(faces)
    volume = np.einsum("ij,ij->", faces[:, 0], np.cross(faces[:, 1], faces[:, 2])) / 6
    assert np.isclose(volume, np.ptp(xs) * np.ptp(ys) * np.ptp(zs))
    return faces


def without_shared(faces):
    middle = np.round(faces.mean(axis=1), 6)
    _u, where, count = np.unique(middle, axis=0, return_inverse=True, return_counts=True)
    return faces[count[where.ravel()] == 1]


azimuths = np.radians(np.concatenate([np.arange(46.0, 135.0, 4.0), np.arange(226.0, 315.0, 4.0)]))        # left and right
look = to_axis_frame(np.stack([-np.sin(azimuths) * np.cos(0.1), np.cos(azimuths) * np.cos(0.1), np.full(46, np.sin(0.1))], 1))
db = lambda power: 10 * np.log10(np.maximum(power, 1e-300) * 4 * np.pi)


def looks_at(faces):
    shape = MeshShape(to_axis_frame(faces))
    field = MeshBody(shape).fields(look, np.array([6.0]))[:, 0, :2]
    power = (np.abs(field) ** 2).mean(axis=1)
    return shape, db(power.reshape(2, 23).mean(axis=1))


hull = gridded([-0.3, -0.02, 0.02, 0.3], [-0.5, -0.1, 0.2, 0.5], [-0.1, 0.1])
pylon = gridded([-0.02, 0.02], [-0.1, 0.2], [0.1, 0.35])
half = gridded([0.0, 0.3], [-0.5, 0.5], [-0.1, 0.1])
mirrored = half * [-1.0, 1.0, 1.0]
def inside(faces, lows, highs):
    """Which faces have their middle inside a box or on its skin."""
    middle = faces.mean(axis=1)
    return np.all((middle > np.array(lows) - 1e-9) & (middle < np.array(highs) + 1e-9), axis=1)


exact = {"pylon": looks_at(without_shared(np.concatenate([hull, pylon])))[1], "two h": looks_at(without_shared(np.concatenate([half, mirrored[:, ::-1]])))[1]}
wrong = 0
for name, one, other in (("pylon on a hull, both right", hull, pylon), ("pylon on a hull, pylon inside out", hull, pylon[:, ::-1]),
                         ("two halves, both right", half, mirrored[:, ::-1]), ("two halves, one mirrored", half, mirrored)):
    shape, found = looks_at(np.concatenate([one, other]))
    asked = exact[name[:5]]
    off = np.abs(found - asked).max()
    wrong += off > 0.3
    print(f"{'WRONG' if off > 0.3 else 'right'} {name:34s} left and right looks {found[0]:6.1f} and {found[1]:6.1f} dBsm, as one solid "
          f"{asked[0]:6.1f} and {asked[1]:6.1f}; parts said to be open: {shape.open_part_count} of {shape.part_count}")
# A wing through the hull, against the solid that both form together.
ys, zs = [-0.5, -0.1, 0.1, 0.5], [-0.1, -0.02, 0.02, 0.1]
body, wing = gridded([-0.3, 0.3], ys, zs), gridded([-0.8, -0.3, 0.3, 0.8], [-0.1, 0.1], [-0.02, 0.02])
side = np.isclose(np.abs(body.mean(axis=1)[:, 0]), 0.3)
hole = side & inside(body, (-1, -0.1, -0.02), (1, 0.1, 0.02))
together = np.concatenate([body[~hole], wing[~inside(wing, (-0.3, -1, -1), (0.3, 1, 1))]])
print("the solid that both form together: " + ("closed" if not looks_at(together)[0].open_part_count else "OPEN, the check is wrong"))
_s, asked = looks_at(together)
for name, other in (("wing through the hull", wing), ("the same, wing inside out", wing[:, ::-1])):
    shape, found = looks_at(np.concatenate([gridded([-0.3, 0.3], [-0.5, 0.5], [-0.1, 0.1]), other]))
    off = np.abs(found - asked).max()
    wrong += off > 0.3
    print(f"{'WRONG' if off > 0.3 else 'right'} {name:34s} left and right looks {found[0]:6.1f} and {found[1]:6.1f} dBsm, as one solid "
          f"{asked[0]:6.1f} and {asked[1]:6.1f}; parts said to be open: {shape.open_part_count} of {shape.part_count}")

# Sheets that can be seen. The duct is open to the left and right, its wall stands in the middle.
def both_sides(points):
    a, b, c, d = np.asarray(points, float)
    front = np.array([[a, b, c], [a, c, d]])
    return np.concatenate([front, front[:, ::-1]])


def duct(low, high, t=0.02):
    """Four walls of thickness t around the x axis from low to high, open at both ends, with corners at x = 0."""
    outer, inner, xs = 0.15, 0.15 - t, [low, 0.0, high]
    ring = lambda r: np.array([[-r, -r], [r, -r], [r, r], [-r, r]])
    faces = []
    quad = lambda *p: faces.extend([np.array([p[0], p[1], p[2]], float), np.array([p[0], p[2], p[3]], float)])
    for k in range(4):
        n = (k + 1) % 4
        o, p, i, j = ring(outer)[k], ring(outer)[n], ring(inner)[k], ring(inner)[n]
        for a, b in zip(xs, xs[1:]):
            quad([a, *o], [a, *p], [b, *p], [b, *o])
            quad([a, *i], [b, *i], [b, *j], [a, *j])
        quad([low, *o], [low, *i], [low, *j], [low, *p])
        quad([high, *o], [high, *p], [high, *j], [high, *i])
    faces = np.array(faces)
    volume = np.einsum("ij,ij->", faces[:, 0], np.cross(faces[:, 1], faces[:, 2])) / 6
    return faces if volume > 0 else faces[:, ::-1]


r = 0.13
wall = both_sides([[0, -r, -r], [0, r, -r], [0, r, r], [0, -r, r]])
plate = gridded([-0.0005, 0.0005], [-r, r], [-r, r])
thick = duct(-0.2, 0.2)
thin = thick[np.all(np.abs(np.abs(thick[..., 1:]).max(axis=2) - r) < 1e-9, axis=1)][:, ::-1]        # its inner skin alone, facing out
for name, around in (("a wall across a duct", thick), ("a wall across a duct of one skin", thin)):
    (_s, asked), (_s, found), (_s, without) = (looks_at(np.concatenate([around, *more])) for more in ([plate], [wall], []))
    off = np.abs(found - asked).max()
    wrong += off > 1.5
    print(f"{'WRONG' if off > 1.5 else 'right'} {name:34s} left and right looks {found[0]:6.1f} and {found[1]:6.1f} dBsm, with a plate "
          f"{asked[0]:6.1f} and {asked[1]:6.1f}, without a wall {without[0]:6.1f} and {without[1]:6.1f}")
print("ALL RIGHT" if not wrong else f"{wrong} WRONG")
sys.exit(bool(wrong))
