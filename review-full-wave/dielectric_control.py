"""Same-system controls. Use UPD-275 unchanged, intercept only the in-memory LAPACK solve."""

from unittest.mock import patch
import numpy as np
from scipy import linalg as la
from dielectric_build import (
    cad,
    fw,
    az,
    grid,
    folder,
    base,
    impedance,
    eta,
    c0,
    angles,
    sphere,
    db,
)


def controls(mesh, mhz, z, label, loss=0.1, double=True):
    print(mhz, label, loss, len(mesh.faces), flush=True)
    with patch.object(fw, "_LOSS", loss):
        model = fw.System(mesh, mhz / 1000.0, threads=1, impedance=[0, z])
    model.fill()
    if double:
        # Do this before factor(), which overwrites the matrix in place.
        lu = la.lu_factor(model.matrix.astype(complex, order="F"), overwrite_a=True)
    model.factor()

    def read():
        y = model.fields(angles(az)[0])
        return db(4 * np.pi * abs(y[:, [1, 0]].ravel()) ** 2)

    y = read()
    dp = y
    if double:

        def promote(factors, piv, b, trans, overwrite_b):
            assert trans == 1
            return la.lu_solve(lu, b.astype(complex)), 0

        with patch.object(la.lapack, "cgetrs", promote):
            dp = read()
    lengths = np.linalg.norm(
        mesh.triangles - np.roll(mesh.triangles, 1, axis=1), axis=-1
    )
    np.savez_compressed(
        folder / f"ctrl_{label}_{mhz}.npz",
        single=y,
        dp=dp,
        compared=double,
        count=len(mesh.faces),
        edge=lengths.max() * (mhz * 1e6 / c0),
        loss=loss,
    )
    print("max LU difference", max(abs(y - dp)), flush=True)


def stress():
    pts, idx = np.unique(
        (base * sphere(0.44, 6)).reshape(-1, 3), axis=0, return_inverse=True
    )
    ids = np.ones(720, int)
    mesh = fw.Skin(pts, idx.reshape(-1, 3), 0 * ids, ids)
    for loss, name in [(0.0, "equal"), (0.1, "default")]:
        controls(mesh, 1500, 0.01 / eta - 0.5j, "stress-" + name, loss)


def selected(body, frequencies):
    skin, size = cad(body)
    zs = np.array([impedance(f) / eta for f in grid])
    for group, top, side in fw.Plan(size, grid / 1000, len(az), zs[None]).groups:
        for i in group:
            f = grid[i]
            if f not in frequencies:
                continue
            mesh = fw.even(skin, side)
            controls(mesh, f, zs[i], body + "-default")
            controls(mesh, f, zs[i], body + "-equal", loss=0.0, double=False)
            if body == "disk":
                for s in [0.75, 0.55]:
                    controls(
                        fw.even(skin, side * s), f, zs[i], f"disk-{s}", double=False
                    )


def focused():
    for body in ("sphere", "disk"):
        path = next(folder.glob(f"trial_{body}_focus_*.npz"))
        f = float(path.stem.split("_")[-1])
        skin, size = cad(body)
        z = impedance(f) / eta
        side = size.side(f / 1000, fw.finer_for([[z]], 1)[0])
        controls(fw.even(skin, side), f, z, body + "-focus")


def further():
    skin, size = cad("disk")
    zs = np.array([impedance(f) / eta for f in grid])
    for group, top, side in fw.Plan(size, grid / 1000, len(az), zs[None]).groups:
        if 1450 in grid[group]:
            controls(
                fw.even(skin, side * 0.46),
                1450,
                impedance(1450) / eta,
                "disk-0.46",
                double=False,
            )


if __name__ == "__main__":
    stress()
    selected("disk", [1250, 1325, 1350, 1450, 1500])
    focused()
