"""Synthetic CAD falsification fixtures with known analytic solid relationships.
The fixture oracle uses box bounds. It is not a triangle intersection library.
"""

import csv
from collections import Counter, defaultdict
import numpy as np


def prism(p, y):
    # Counterclockwise x,z footprint extruded in y. Ear clipping for the stepped outline.
    import triangle

    n = len(p)
    seg = np.c_[np.arange(n), np.roll(np.arange(n), -1)]
    tri = triangle.triangulate(dict(vertices=p, segments=seg), "pQ")["triangles"]
    a = np.array([[x, 0, z] for x, z in p], float)
    b = a + [0, y, 0]
    sides = []
    for i, j in seg:
        sides.extend([[a[i], b[i], b[j]], [a[i], b[j], a[j]]])
    return np.vstack([a[tri], b[tri[:, ::-1]], sides])


def box(x=1, y=1, z=1):
    return prism([(0, 0), (x, 0), (x, z), (0, z)], y)


def metrics(t):
    v, idx = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    idx = idx.reshape(-1, 3)
    edges = Counter()
    link = defaultdict(list)
    for a, b, c in idx:
        for i, j, m in [(a, b, c), (b, c, a), (c, a, b)]:
            edges[i, j] += 1
            link[i].append((j, m))
    bad = sum(1 for i, j in edges if edges[i, j] != 1 or edges[j, i] != 1)
    badv = 0
    for pairs in link.values():
        neighbors = dict(pairs)
        x = pairs[0][0]
        while x in neighbors:
            x = neighbors.pop(x)
        badv += bool(neighbors or x != pairs[0][0])
    area2 = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    lengths = np.linalg.norm(t - np.roll(t, 1, axis=1), axis=2)
    return bad, badv, min(area2 / lengths.max(axis=1) ** 2), lengths.max()


def main():
    a = box()
    gap = a.copy()
    gap[0:2, :, 1] -= 0.000001
    shapes = [
        (
            "sliver",
            prism([(0, 0), (0.0000001, 0), (1, 0), (1, 1), (0, 1)], 1),
            "remesh",
        ),
        ("long", box(30, 1, 0.5), "remesh"),
        (
            "step",
            prism(
                [(0, 0), (1, 0), (1, 0.1), (0.5, 0.1), (0.5, 0.1001), (0, 0.1001)], 1
            ),
            "preserve",
        ),
        ("blunt", box(1, 0.5, 0.01), "resolve"),
        ("thin", box(1, 0.5, 0.02), "resolve"),
        ("gap", gap, "refuse"),
        ("hole", a[1:], "refuse"),
        ("duplicate", np.vstack([a, a[0:1]]), "refuse"),
        ("nested", np.vstack([a, box(0.2, 0.2, 0.2) + 0.3]), "refuse"),
    ]
    for name, shift in [
        ("separate", [1.1, 0, 0]),
        ("overlap", [0.3, 0.4, 0.5]),
        ("point", [1, 1, 1]),
        ("coincident face", [1, 0, 0]),
    ]:
        shapes.append(
            (
                name,
                np.vstack([a, a + shift]),
                "couple" if name == "separate" else "refuse",
            )
        )
    with open("data/C2.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "case",
                "triangles",
                "bad_directed_edges",
                "bad_vertex_links",
                "min_altitude_over_side",
                "max_side_lambda",
                "recommendation",
            ]
        )
        for name, t, action in shapes:
            row = [name, len(t), *metrics(t), action]
            w.writerow(row)
            print(*row)
            if name in ["nested", "overlap", "point", "separate"]:
                assert row[2] == 0
            if name == "point":
                assert row[3] > 0
            if name in ["gap", "hole", "duplicate"]:
                assert row[2] > 0


if __name__ == "__main__":
    main()
