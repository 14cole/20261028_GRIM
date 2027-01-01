"""real_flats.py CHECKOUT: does the rule of trial.diff keep the edges of a flat that the body really has?

A tube 6 in wide and 50 in long with a flat along all of it, in the few long triangles of a CAD export: two span the
flat. PO takes the flat's two long edges from a width of 3 in on; below that they turn by less than 30 degrees, and
PO counts the sides beside them as part of the same round shape. CHECKOUT is one with trial.diff.
"""
import math
import pathlib
import sys

import numpy as np

IN = 0.0254


def tube(sides, width):
    """Triangles in inches, the axis along z: a tube of so many flat sides around what the flat leaves."""
    half = math.asin(width / 6)
    around = np.linspace(half, 2 * math.pi - half, sides + 1)
    ring, t = np.stack([3 * np.cos(around), 3 * np.sin(around)], axis=1), []
    for one, two in zip(ring, np.roll(ring, -1, axis=0)):
        a, b, c, d = [*one, 0], [*two, 0], [*one, 50], [*two, 50]
        t += [[a, b, d], [a, d, c], [[0, 0, 50], c, d], [[0, 0, 0], b, a]]
    return np.array(t, float)


def main():
    checkout = pathlib.Path(sys.argv[1]).resolve()
    sys.path[:0] = [str(checkout), str(checkout / "tools/GHOST")]
    from GRIM_Backend.po.calculation import mesh_estimate as m, round_body

    wrong = 0
    for sides in (24, 48, 96):
        for width in (1.0, 2.0, 3.0, 4.0):
            shape = m.MeshShape(tube(sides, width) * IN)
            body = round_body.find_round_body(shape.triangles, shape.skin)
            edges = m.MeshBody(shape, bounces=1).edges_at([1.0])
            taken, kept = (each.length[np.abs(each.along @ body.axis) > 0.99].sum() / IN
                           for each in (edges, m._real_edges(edges, body, shape.triangles)))
            wrong += taken != kept
            print(f"{sides} flat sides, a real flat {width:g} in wide: {taken:.0f} in of edge along the tube, "
                  f"{kept:.0f} in kept{'' if taken == kept else ': WRONG'}")
    print(f"=== {wrong} wrong" if wrong else "=== all kept")


if __name__ == "__main__":
    main()
