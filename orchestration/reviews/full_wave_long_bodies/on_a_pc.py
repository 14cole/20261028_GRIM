"""on_a_pc.py CHECKOUT GB [per=2.3] MESH.npy[:y] …: a trial, outside GRIM.

The memory that packed_matrix.py needs for a vehicle, told from the drawn skin alone, and the highest frequency that fits into GB
of free memory, with the triangles that the tab takes. The skin is strewn with 30,000 points that stand for the unknowns, and
they are cut as packed_matrix.py cuts the unknowns. Each cut costs ``per`` numbers for each unknown that it meets, for every unknown
on its two sides. per=2.3 was measured at 3 and 6 GHz with tol=3e-4. A run needs 1.25 times the packed matrix, the rows of
1,024 unknowns in each of four threads, and 0.6 GB: that was right to 0.2 GB in nine runs from 3 to 10 GHz. MESH.npy holds
triangles in meters with the nose toward +z, with :y behind it toward +y.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
free, more = float(sys.argv[2]), sys.argv[3:]
sys.argv = [sys.argv[0], sys.argv[1], "none"]
import flat_triangles as f  # noqa: E402
import packed_matrix  # noqa: E402

m, fw = f.m, f.fw
PER = next((float(each[4:]) for each in more if each.startswith("per=")), 2.3)


def strewn(c, many=30000):
    area = 0.5 * np.linalg.norm(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), axis=1)
    rng = np.random.default_rng(3)
    c, (a, b) = c[rng.choice(len(c), many, p=area / area.sum())], rng.random((2, many))
    a, b = np.where(a + b > 1, 1 - a, a), np.where(a + b > 1, 1 - b, b)
    return c[:, 0] + a[:, None] * (c[:, 1] - c[:, 0]) + b[:, None] * (c[:, 2] - c[:, 0])


def packed(points, unknowns, side, leaf=1024):
    """The bytes of the packed matrix, with the thin matrices as they are and in half the memory."""
    each = unknowns / len(points)
    tree = packed_matrix.Packed(points, None, side, leaf=max(8, leaf / each), solve_now=False)
    leaves, todo = 0, [tree.tree]
    while todo:
        part = todo.pop()
        if isinstance(part, int):
            leaves += part ** 2
        else:
            todo += part
    thin = PER * sum(n * met for n, _cut, met in tree.cuts)
    return np.array([8.0 * each ** 2 * (leaves + thin), 8.0 * each ** 2 * (leaves + 0.5 * thin)])


for each in more:
    if each.startswith("per="):
        continue
    path, _, nose = each.partition(":")
    mesh = np.load(path)
    shape = m.MeshShape(mesh if nose == "y" else mesh @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]]))
    points, size = strewn(fw.skin_of(shape).triangles), fw.Size.of(shape)

    def needs(ghz, coated):
        side = size.side(ghz, 1.0)
        n = 1.5 * size.triangles(side) * (1 + coated)
        return n, np.array([8.0 * n * n + 0.4e9, *(1.25 * packed(points, n, side) + 4 * 1024 * 8.0 * n + 0.6e9)])

    n, now = needs(10.0, 0)
    print(f"{os.path.basename(path)}: at 10 GHz bare {n:,.0f} unknowns, {now[0] / 1e9:.0f} GB with the whole matrix, {now[1] / 1e9:.1f} packed, {now[2] / 1e9:.1f} in half the memory", flush=True)
    for name, coated in (("bare", 0), ("coated all over", 1)):
        low, high = np.ones(3), np.full(3, 30.0)
        for _ in range(11):
            middle = (low + high) / 2
            fits = np.array([needs(g, coated)[1][i] <= free * 1e9 for i, g in enumerate(middle)])
            low, high = np.where(fits, middle, low), np.where(fits, high, middle)
        print(f"   {name}: up to {low[0]:.1f} GHz with the whole matrix, {low[1]:.1f} packed, {low[2]:.1f} in half the memory", flush=True)
