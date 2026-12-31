"""coated_refs.py CHECKOUT CODEX_FOLDER MESHES OUT RUN [RUN...]: references for coated vehicles, by Codex's solver, which is not part of GRIM.

CODEX_FOLDER holds check.py, kernel.cpp and kernel.so of the folder review-full-wave on the branch codex/full-wave-review; it was
held against exact coated spheres and GHOST's coated disks (../PO_full_wave_trial). MESHES holds gm_NAME.npy: even triangles made
by gmsh, meters, nose at +z, up at +x. A RUN is NAME:GHZ:CASE[,CASE...], for example codex_1.5_.2:1:fins=magnetic,all=377. CASE says what is
coated: all, fins or body, or two as fins=magnetic&body=dielectric; "bare" is metal. OUT gets NAME_GHZ_CASE.npz with the level in
dBsm at 181 azimuths from the nose to the tail for the elevations 0, 10, 20 and 30, as (724, [VV, HH]).

A triangle belongs to the fins if one of its corners is farther from the axis than the tube.
"""
import os
import sys
import time

import numpy as np

TUBE = {"codex": 0.1016, "canards": 0.0762, "cruise": 0.1016, "cruciform": 0.0889}       # radius of the tubes


def on_fins(name, triangles, axis=2):
    away = np.linalg.norm(np.delete(triangles, axis, axis=2), axis=2)
    return away.max(axis=1) > TUBE[name.split("_")[0]] * 1.002


def ohms(name, ghz, tree):
    import csv
    if name in ("dielectric", "magnetic"):
        with open(f"{tree}/GRIM_Backend/po/example/{name}_100mil.csv") as file:
            rows = np.array([[float(v) for v in row] for row in list(csv.reader(file))[1:]])
        return complex(*[np.interp(ghz * 1e9, rows[:, 0], rows[:, k]) for k in (1, 2)])
    return complex(name)


def skins_of(case, name, triangles, ghz, tree, axis=2):
    """The impedance of each triangle in ohm."""
    z, fins = np.zeros(len(triangles), complex), on_fins(name, triangles, axis)
    if case != "bare":
        for each in case.split("&"):
            where, skin = each.split("=")
            z[{"all": np.ones_like(fins), "fins": fins, "body": ~fins}[where]] = ohms(skin, ghz, tree)
    return z


def system(mesh, z, share):
    """The equations of check.Mesh.system in single precision, without a second copy of them."""
    n = mesh.n
    both = np.bincount(mesh.idx.ravel(), weights=np.repeat(z != 0, 3)) == 2         # sides with a coating on either side
    at = np.where(both, n + np.cumsum(both) - 1, -1)
    size = n + int(both.sum())
    matrix = np.zeros((size, size), np.complex64, order="F")
    for first in range(0, n, 512):
        part = slice(first, min(first + 512, n))
        matrix[part, :n] = (1 - share) * mesh.T[part] + share * mesh.H[part]
        matrix[part, n:] = mesh.K[part][:, both]
        mine = np.flatnonzero(both[part])
        rows = at[part][mine]
        if len(rows):
            matrix[rows[0]:rows[-1] + 1, :n] = -mesh.K[part][mine]
            matrix[rows[0]:rows[-1] + 1, n:] = mesh.T[part][mine][:, both]
    row, column = np.broadcast_arrays(mesh.idx[:, :, None], mesh.idx[:, None])
    np.add.at(matrix, (row, column), 0.5 * mesh.mass * z[:, None, None])
    over = np.divide(1, z, out=np.zeros_like(z), where=z != 0)
    keep = both[row] & both[column]
    np.add.at(matrix, (at[row][keep], at[column][keep]), (0.5 * mesh.mass * over[:, None, None])[keep])
    right = np.asfortranarray(np.vstack([(1 - share) * mesh.B + share * mesh.F, mesh.D[both]]), np.complex64)
    return matrix, right


def main():
    tree, codex, meshes, out = sys.argv[1:5]
    sys.path.insert(0, codex)
    import check
    import scipy.linalg as la
    os.makedirs(out, exist_ok=True)
    az, el = (q.ravel() for q in np.meshgrid(np.arange(181.0), [0.0, 10.0, 20.0, 30.0]))
    for run in sys.argv[5:]:
        name, ghz, cases = run.split(":")
        wave = check.c0 / float(ghz) / 1e9
        drawn = np.load(f"{meshes}/gm_{name}.npy")
        begun = time.time()
        t = np.stack([drawn[..., 2], -drawn[..., 1], drawn[..., 0]], axis=2) / wave     # nose at +x, up at +z
        mesh = check.Mesh(t).operators().incident(-az, el)
        for each in "TKH":                                          # half the memory
            setattr(mesh, each, getattr(mesh, each).astype(np.complex64))
        filled = time.time() - begun
        for case in cases.split(","):
            begun = time.time()
            # exp(-iwt) there: the conjugate
            z = np.conj(skins_of(case, name, drawn, float(ghz), tree)) / check.eta
            some = (z != 0).any()
            matrix, right = system(mesh, z, 0.0 if some else 0.05)
            lu = la.lu_factor(matrix, overwrite_a=True, check_finite=False)
            del matrix
            x = la.lu_solve(lu, right, check_finite=False)
            del lu
            level = check.db(mesh.field(x, z if some else None) * wave ** 2).reshape(-1, 2)[:, ::-1]
            np.savez(f"{out}/{name}_{ghz}_{case}.npz", level=level, coated=float((mesh.area * (z != 0)).sum() / mesh.area.sum()))
            print(f"{name} {ghz} GHz {case}: {len(t)} triangles, {mesh.n} sides of {mesh.L.mean():.3f} wavelengths, {len(x)} unknowns, coated "
                  f"{100 * (mesh.area * (z != 0)).sum() / mesh.area.sum():.0f}%, filled in {filled:.0f} s, solved in {time.time() - begun:.0f} s, peak {level.max():.1f} dBsm", flush=True)


if __name__ == "__main__":
    main()
