"""Exercise UPD-275's own native system and mesher in a separate checkout."""

import os
import sys
from pathlib import Path
from time import perf_counter
import numpy as np
from check import db, angles, sphere, eta, c0
from dielectric_ref import folder, material, az, grid, base, impedance

tree = Path(os.environ.get("FW_TREE", "../../grim-claude")).resolve()
po = tree / "GRIM_Backend/po"
sys.path[:0] = [str(po / "calculation"), str(tree / "tools/GHOST")]
import full_wave as fw
from coated_skin import skin_impedance


def cad(body):
    if body == "sphere":
        t = sphere(0.44, 20) * base
        points, faces = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
        faces = faces.reshape(-1, 3)
        edges = 0.0
    else:
        n = 192
        a = np.arange(n) * 2 * np.pi / n
        ring = np.c_[0 * a + 0.09, 0.58 * np.cos(a), 0.58 * np.sin(a)]
        points = (
            np.vstack((ring, ring * [-1, 1, 1], [0.09, 0, 0], [-0.09, 0, 0])) * base
        )
        faces = []
        for i in range(n):
            j = (i + 1) % n
            faces.extend(
                [
                    [2 * n, i, j],
                    [2 * n + 1, n + j, n + i],
                    [i, i + n, j + n],
                    [i, j + n, j],
                ]
            )
        faces = np.array(faces)
        edges = 2 * n * np.linalg.norm(points[1] - points[0])
    t = points[faces]
    normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    assert (np.sum(normal * t[:, 0], axis=1) > 0).all()
    size = fw.Size(np.linalg.norm(normal, axis=1).sum() / 2, edges, 1.0)
    return fw.Skin(points, faces, np.zeros(len(t), int), np.ones(len(t), int)), size


def meshes(body):
    skin, size = cad(body)
    path = po / "example" / material
    assert path.read_text() == (folder / material).read_text()
    z = skin_impedance(path, grid / 1000)
    np.testing.assert_allclose(z, [impedance(f) / eta for f in grid], rtol=1e-12)
    for group, top, side in fw.Plan(size, grid / 1000, len(az), z[None]).groups:
        mesh = fw.even(skin, side)
        for j in group:
            yield grid[j], z[j], mesh, side


def solve(mesh, f, z, loss=0.1):
    old = fw._LOSS
    try:
        fw._LOSS = loss
        sys1 = fw.System(mesh, f / 1000.0, threads=1, impedance=[0, z])
    finally:
        fw._LOSS = old
    sys1.fill()
    sys1.factor()
    field = sys1.fields(angles(az)[0])
    return db(4 * np.pi * abs(field[:, [1, 0]].ravel()) ** 2)


if __name__ == "__main__":
    for body in ("disk", "sphere"):
        for f, z, mesh, side in meshes(body):
            t = perf_counter()
            y = solve(mesh, f, z)
            L = c0 / (f * 1e6)
            lengths = np.linalg.norm(
                mesh.triangles - np.roll(mesh.triangles, 1, axis=1), axis=-1
            )
            out = [side, lengths.max() / L, len(lengths)]
            np.savetxt(folder / f"{body}_{f}.txt", np.r_[out, y], fmt="%.12f")
            print(
                body, f, *out, round(perf_counter() - t, 2), min(y), max(y), flush=True
            )
