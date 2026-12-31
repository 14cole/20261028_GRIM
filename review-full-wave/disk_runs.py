"""Run submitted defaults on the same disk with different frequency lists."""

from time import perf_counter
from unittest.mock import patch

import numpy as np
from scipy import linalg as la

from check import angles, c0, db, eta
from dielectric_build import az, cad, fw, grid, impedance, material, po, skin_impedance
from disk_band_ref import band, folder


def plans(frequencies, keep):
    """Let the real planner choose the mesh for each requested frequency."""
    skin, size = cad("disk")
    fs = np.asarray(frequencies)
    zs = skin_impedance(po / "example" / material, fs / 1000.0)
    np.testing.assert_allclose(zs, [impedance(f) / eta for f in fs], rtol=1e-12)
    for group, top, side in fw.Plan(size, fs / 1000.0, len(az), zs[None]).groups:
        selected = [i for i in group if fs[i] in keep]
        if not selected:
            continue
        mesh = fw.even(skin, side)
        for i in selected:
            yield fs[i], zs[i], mesh, side, top


def solve(mesh, f, z, compare=False):
    # Do not pass or set a damping floor. Exercise the submitted default.
    model = fw.System(mesh, f / 1000.0, threads=1, impedance=[0, z])
    model.fill()
    if model.matrix.dtype != np.complex64:
        raise RuntimeError("Expected the single-precision system")
    if compare:
        lu = la.lu_factor(model.matrix.astype(complex, order="F"), overwrite_a=True)
    model.factor()

    def read():
        result = model.fields(angles(az)[0])
        return db(4 * np.pi * abs(result[:, [1, 0]].ravel()) ** 2)

    levels = read()
    if not compare:
        return levels, None
    calls = 0

    def promote(factors, piv, b, trans, overwrite_b):
        nonlocal calls
        if trans != 1:
            raise ValueError("Unexpected solver storage order")
        calls += 1
        return la.lu_solve(lu, b.astype(complex)), 0

    with patch.object(la.lapack, "cgetrs", promote):
        precise = read()
    if not calls:
        raise RuntimeError("Double-precision comparison did not run")
    return levels, precise


def simulate(name, plan, factor=1):
    f, z, mesh, side, top = plan
    if factor != 1:
        mesh = fw.even(cad("disk")[0], side * factor)
    start = perf_counter()
    y, _ = solve(mesh, f, z)
    edge = (
        np.linalg.norm(
            mesh.triangles - np.roll(mesh.triangles, 1, axis=1), axis=2
        ).max()
        * f
        * 1e6
        / c0
    )
    print(
        name,
        f,
        len(mesh.faces),
        round(min(y), 4),
        round(perf_counter() - start, 2),
        flush=True,
    )
    np.savez(
        folder / f"{name}_{f}.npz",
        levels=y,
        triangles=len(mesh.faces),
        edge=edge,
        target_m=side * factor,
        top=top,
        ohms=z * eta,
    )


def sweep():
    for case in plans(np.union1d(grid, band), band):
        simulate("extended", case)
    for case in plans(band, band):
        simulate("local", case)
    for f in band:
        simulate("alone", next(plans([f], [f])))


def controls():
    for name, frequencies in [("extended", grid), ("local", band), ("alone", [1450])]:
        case = next(plans(frequencies, [1450]))
        f, z, mesh, _side, _top = case
        y, dp = solve(mesh, f, z, compare=True)
        np.savez(folder / f"lu_{name}.npz", levels=y, precise=dp)
        print(name, "LU difference", max(abs(y - dp)), flush=True)
        simulate("fine_" + name, case, 0.46)


def refine_minimum():
    for case in plans(np.union1d(grid, band), [1445, 1446]):
        simulate("fine_extended", case, 0.46)


if __name__ == "__main__":
    sweep()
