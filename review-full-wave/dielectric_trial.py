"""Independent two-current RWGs. Compare Claude's mixed SVD, Gram form and double."""

import csv
from time import perf_counter
import numpy as np
import scipy.linalg as la
from dielectric_ref import az, grid, folder, impedance
from check import Mesh, sphere, db, c0, eta
from disk import disk
from probes import checks, probes

hard = 0.01 + 1j * eta / 2
weights = (0.001, 0.003, 0.01, 0.03, 0.1, 0.3)
single = np.complex64


def interior(body, scale):
    p = probes(body, 0.44)
    if body == "disk":
        # Off-grid checks are separate from the 20 fitted points.
        p = np.random.default_rng(81).permutation(p)[:40]
    else:
        p = p.reshape(20, 2, 3).transpose(1, 0, 2).reshape(40, 3)
    return p * scale


def trial(body, f, label, level, all_weights=False, qr=False):
    start = perf_counter()
    scale = f / 1500
    z = hard / eta if label == "stress" else np.conj(impedance(f)) / eta
    t = disk(level, 0.18, [1] * 4)[0] if body == "disk" else sphere(0.44, level)
    g = Mesh(t * scale).operators().incident(az)
    A, B = g.system(z)
    P, Q = checks(g, interior(body, scale))
    wt = np.median(la.norm(A[::37], axis=1)) / np.median(la.norm(P, axis=1))
    p, q = P[:60], Q[:60]
    W = weights if all_weights else [0.01]
    data = {}
    detail = []

    def add(tag, x, a=0):
        key = tag + ("_" + str(a) if a else "")
        y = db(g.field(x, z) * (c0 / (f * 1e6)) ** 2)
        data[key] = y
        detail.append((key, max(la.norm(P[60:] @ x - Q[60:], axis=0) / np.sqrt(20))))

    for tp in [complex, single]:
        code = "64" if tp == single else "128"
        lu = la.lu_factor(A.astype(tp, order="F"), overwrite_a=True)
        if tp == complex:
            rc, info = la.lapack.zgecon(lu[0], la.norm(A, 1))
            assert info == 0

        def inv(r, trans=0):
            return la.lu_solve(lu, r.astype(tp), trans=trans)

        X = inv(B)
        add("raw" + code, X)
        # A has opposite signs across the off-diagonal. Solve A.T Y.T = P.T.
        Y = inv(p.T, 1).T
        x = X.astype(complex)
        R = q - p @ x
        u, s, vh = la.svd(Y.astype(complex), full_matrices=False)
        V = inv(vh.conj().T).astype(complex)
        if tp == single and all_weights:
            G = Y @ Y.conj().T
            H = inv(Y.conj().T)
            rr = q.astype(single) - p.astype(single) @ X
        for a in W:
            w = a * wt
            dx = V @ ((s / (s * s + 1 / w**2))[:, None] * (u.conj().T @ R))
            add("svd" + code, x + dx, a)
            if tp == single and all_weights:
                add(
                    "gram64",
                    X
                    + H
                    @ np.linalg.solve(
                        G + np.eye(len(p), dtype=single) * single(w**-2), rr
                    ),
                    a,
                )
            if qr and a == 0.01 and tp == complex:
                # Direct least squares in double on selected columns.
                ix = [0, 27, 110, 181, 297, 361]
                v, t = la.qr(np.vstack((A, w * p)), mode="economic", overwrite_a=True)
                xx = la.solve_triangular(
                    t, v.conj().T @ np.vstack((B[:, ix], w * q[:, ix]))
                )
                qr_err = la.norm(xx - (x + dx)[:, ix]) / la.norm(xx)
                assert qr_err < 1e-7, qr_err
    name = f"{body}_{label}_{f}"
    np.savez_compressed(folder / f"trial_{name}.npz", **data)
    with open(folder / f"info_{name}.csv", "w") as file:
        writer = csv.writer(file, lineterminator="\n")
        for tag, e in detail:
            writer.writerow(
                [
                    body,
                    label,
                    f,
                    len(g.t),
                    g.L.max(),
                    1 / rc,
                    wt,
                    tag,
                    e,
                    qr_err if qr else "",
                ]
            )
    diff = max(abs(data["svd64_0.01"] - data["svd128_0.01"]))
    print(
        name, len(A), round(1 / rc), diff, round(perf_counter() - start, 2), flush=True
    )


if __name__ == "__main__":
    trial("sphere", 1500, "stress", 6, True, True)
    for f in dict.fromkeys((1500, 1000, 2000, *grid)):
        for body, level in [("disk", 0.12), ("sphere", 4)]:
            trial(body, f, "fixed", level, f % 500 == 0, f == 1500)
    trial("disk", 1500, "fine", 0.085)
