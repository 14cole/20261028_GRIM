"""Check a submitted build against locked GHOST cuts, Mie and double precision."""

import argparse
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

import dielectric_trial
from check import db, eta, mie, sphere
from dielectric_build import base, cad, fw, grid
from disk_runs import plans, solve

data = Path("data/dielectric")


def disk_reference():
    with (data / "ghost_refinement.csv").open() as stream:
        rows = [r for r in csv.DictReader(stream) if r["MHz"] == "1450"]
    looks = [(int(r["az_deg"]), int(r["el_deg"]), r["pol"]) for r in rows]
    expected = [(i, 0, p) for i in range(181) for p in ("HH", "VV")]
    if looks != expected:
        raise ValueError("Incomplete or misordered reference")
    return tuple(np.array([float(r[f"n{n}_dBsm"]) for r in rows]) for n in [60, 90])


def sphere_case():
    points, faces = np.unique(
        (base * sphere(0.44, 6)).reshape(-1, 3), axis=0, return_inverse=True
    )
    ids = np.ones(len(faces.ravel()) // 3, int)
    mesh = fw.Skin(points, faces.reshape(-1, 3), 0 * ids, ids)
    z = 0.01 / eta - 0.5j
    result, precise = solve(mesh, 1500, z, compare=True)
    ref = np.full(362, db(mie(0.44, z.conjugate(), 52) * base**2))
    return result, precise, ref


def svd_error():
    # Independent probe experiment outside the production algorithm.
    with TemporaryDirectory() as temp:
        path = Path(temp)
        with patch.object(dielectric_trial, "folder", path):
            dielectric_trial.trial("disk", 1451.4404, "focus", 0.12, True, True)
        with np.load(path / "trial_disk_focus_1451.4404.npz") as out:
            return float(
                np.max(
                    [
                        abs(out[f"svd64_{a}"] - out[f"svd128_{a}"])
                        for a in dielectric_trial.weights
                    ]
                )
            )


def evaluate(label, y, ref):
    if y.shape != ref.shape or y.shape != (362,) or not np.isfinite([y, ref]).all():
        raise ValueError(f"Invalid levels in {label}")
    err = y - ref
    j = int(np.argmax(abs(err)))
    bad = abs(err) > 3
    depth = ref.max() - ref
    print(
        f"{label}: {sum(bad)}/362 misses, worst {j // 2} deg {('HH', 'VV')[j % 2]} "
        f"{y[j]:.4f} vs {ref[j]:.4f} dBsm, {err[j]:+.4f} dB, {depth[j]:.4f} dB down"
    )
    return np.abs(err)


def run(fine=False, strict=False):
    failures = []

    def check(ok, message):
        if not ok:
            failures.append(message)

    def precision(name, y, precise):
        diff = max(abs(precise - y))
        print(f"{name} single vs double LU: {diff:.6f} dB maximum")
        check(
            np.isfinite(precise).all() and diff <= 0.01,
            f"{name} LU change exceeds 0.01 dB",
        )

    y, precise, ref = sphere_case()
    err = evaluate("Stress sphere at 1500 MHz", y, ref)
    check(max(err) <= 0.2, "Stress sphere exceeds 0.2 dB")
    precision("Sphere", y, precise)

    r60, r90 = disk_reference()
    with (data / "looks.csv").open() as stream:
        rows = [
            r
            for r in csv.DictReader(stream)
            if r["body"] == "disk" and r["MHz"] == "1450"
        ]
    np.testing.assert_allclose(
        [float(r["reference_dBsm"]) for r in rows], r60, rtol=0, atol=1e-8
    )
    baseline = np.array([abs(float(r["signed_dB"])) for r in rows])
    f, z, mesh, side, top = next(plans(grid, [1450]))
    print(
        f"Original frequency list, group top {top:g} GHz, {len(mesh.faces)} triangles"
    )
    y, precise = solve(mesh, f, z, compare=True)
    err = evaluate("Default disk at 1450 MHz", y, r60)
    precision("Disk", y, precise)
    # Preserve every passing look. The two original outliers may improve.
    limit = np.where(baseline > 3, baseline + abs(r90 - r60) + 0.01, 3)
    check(
        (err <= limit).all(),
        "New default disk miss or worse than the recorded outliers",
    )
    if strict:
        check(max(err) <= 3, "Default disk exceeds the 3 dB accuracy target")
    if fine:
        refined = fw.even(cad("disk")[0], 0.46 * side)
        print(f"Refined disk, {len(refined.faces)} triangles")
        y, _ = solve(refined, f, z)
        err = evaluate("Refined disk at 1450 MHz", y, r60)
        check(
            max(err) <= 3 and np.max(abs(y - r90)) <= 3,
            "Refined disk misses against GHOST",
        )
    svd = svd_error()
    print(
        f"Independent mixed vs double SVD at 1451.4404 MHz, six weights: {svd:.6f} dB maximum"
    )
    check(np.isfinite(svd) and svd <= 0.01, "Mixed SVD exceeds 0.01 dB versus double")
    if failures:
        raise SystemExit("FAILED: " + " | ".join(failures))
    print(
        "PASS: "
        + (
            "strict accuracy and precision checks"
            if strict
            else "regression checks relative to UPD-275"
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fine",
        action="store_true",
        help="Also remesh at 46 percent of the planned side and require all looks within 3 dB.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail even for the two known default-mesh misses.",
    )
    run(**vars(parser.parse_args()))
