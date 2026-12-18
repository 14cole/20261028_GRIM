"""Study reference sensitivity without changing any primary pass/fail decision."""

import argparse
import msvcrt
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from config import FIELD, RAW, check, dump, environment, read, setup, setup_job
from tables import write

SMALL = ("again56t4", "again56t1")
SMALL_ANGLES = {"HH": (68, 69, 190, 192, 203, 221, 222, 268)}
SMALL_VARIANTS = {"HH": ("w-off", "w-auto", "w-qr", "t-off", "t-auto", "t-qr")}
ROOT = RAW / "roundoff"
CASES = ("coatHighP3", "coatHighP3t1")
ANGLES = {"VV": (94, 156), "HH": (76, 77)}
VARIANTS = {"VV": ("t-off", "t-auto", "t-qr"), "HH": ("w-auto", "w-qr")}


OUTPUT = "roundoff/"


def one(key):
    import numpy as np
    from scipy.linalg import solve

    import compensated as acc
    import observer
    import worker
    from extract import fields
    from field_balance import gradient
    from metrics import fingerprint

    prior = RAW / (key + "-lu")
    dest = ROOT / key
    old = read(prior / "worker.json")
    job = old["job"].copy()
    job["sources"] = []
    assert job["storage"] == "memory" and job["degree"] == 3
    setup(check(setup_job(job)))
    dest.mkdir(exist_ok=False)
    dump(dest / "job.json", dict(job=job))
    dense = observer.dense
    reference = fields(prior.name)
    measurements = []
    errors = []

    def inspect(folder, spec, f, b, y, event):
        dense(folder, spec, f, b, y, event)
        start = event["start"]
        selected = [a for a in ANGLES.get(event["pol"], ()) if start <= a < start + event["count"]]
        if not selected:
            return
        parent = sys._getframe(2)
        p = event["pol"]
        ch = ("VV", "HH").index(p)
        peak = max(abs(reference[:, ch]))
        assert (start, event["count"]) in ((0, 256), (256, 105))
        assert parent.f_code.co_name == "_solve_fields"
        assert parent.f_locals["factor"] is f
        mark = fingerprint(f.a)
        n = len(f.a)
        try:
            for angle in selected:
                col = y[:, angle - start]
                rhs = b[:, angle - start]
                v = reference[angle, ch]
                functional = gradient(parent.f_locals, angle, n, f)
                z = solve(
                    f.a.T,
                    functional,
                    assume_a="gen",
                    check_finite=True,
                    overwrite_a=False,
                    overwrite_b=False,
                )
                r = acc.residual(f.a, col, rhs, f.checkpoint)
                ad = acc.residual(f.a.T, z, functional, f.checkpoint)
                adjoint = max(abs(ad)) / (np.max(abs(f.a).sum(0)) * max(abs(z)) + max(abs(functional)))
                assert adjoint <= 1e-12
                shift = acc.dot(z, r)
                proj = acc.dot(functional, col)
                projected = proj + shift
                key_row = int((abs(z) * abs(r)).argmax())
                line = f.a[key_row, :]
                checked = acc.decimal_difference(rhs[key_row], line, col)
                denominator = f.matrix_inf * max(abs(col)) + max(abs(rhs))
                assert abs(checked - r[key_row]) / denominator < 1.0e-27
                assert abs(v - proj) / peak < 2.0e-13
                assert fingerprint(f.a) == mark

                def digest(a):
                    return fingerprint(np.ascontiguousarray(a)[None, :])

                tag = f"{key}-{p}-{angle}"
                np.savez(dest / (tag + ".npz"), a=line, b=rhs, y=col, z=z, l=functional, r=r)
                out = dict(
                    tag=tag,
                    ref=prior.name,
                    threads=job["threads"],
                    pol=p,
                    angle=angle,
                    n=n,
                    mesh=event["mesh"],
                    matrix=mark,
                    vector=digest(rhs),
                    functional=digest(functional),
                    coefficients=digest(col),
                    row=key_row,
                    norm_den=float(denominator),
                    peak=float(peak),
                    transpose_backward=float(adjoint),
                    physical=float(max(abs(r)) / denominator),
                    decimal_row_difference=float(abs(r[key_row] - checked) / denominator),
                    projection_gap=float(abs(v - proj) / peak),
                    estimated_ref_gap=float(abs(projected - v) / peak),
                    dual_gap=float(abs(shift) / peak),
                )
                for k, u in (
                    ("original", v),
                    ("reprojected", proj),
                    ("response", shift),
                    ("estimated", projected),
                ):
                    out.update({k + "_re": float(u.real), k + "_im": float(u.imag)})
                measurements.append(out)
                for mode in VARIANTS[p]:
                    label = key + "-" + mode
                    observed = fields(label)[angle, ch]
                    original = abs(observed - v) / peak
                    diff = acc.residual(functional[None, :], col, np.array([observed]))[0] - shift
                    diagnostic = abs(diff) / peak
                    errors.append(
                        dict(
                            tag=tag,
                            run=label,
                            threads=job["threads"],
                            variant=mode,
                            pol=p,
                            angle=angle,
                            delivered_re=float(observed.real),
                            delivered_im=float(observed.imag),
                            original=float(original),
                            over=int(original > FIELD),
                            estimated=float(diagnostic),
                            estimate_delta_re=float(diff.real),
                            estimate_delta_im=float(diff.imag),
                            peak=float(peak),
                        )
                    )
                print(tag, "relative reference shift", out["estimated_ref_gap"], flush=True)
        finally:
            del parent

    with patch.object(observer, "dense", inspect):
        worker.main(dest)
    new = read(dest / "worker.json")
    assert new["field_sha"] == old["field_sha"]
    for u, v in zip(old["batches"], new["batches"], strict=True):
        assert all(u[k] == v[k] for k in ("solution", "mesh", "rhs", "lu_physical", "lu_equilibrated"))
    assert len(measurements) == sum(map(len, ANGLES.values()))
    dump(dest / "sensitivity.json", dict(measurements=measurements, errors=errors))


def run():
    import numpy as np

    all_refs = []
    all_results = []
    for key in CASES:
        dest = ROOT / key
        if not (dest / "sensitivity.json").is_file():
            tmp = ROOT / "tmp"
            tmp.mkdir(parents=True, exist_ok=True)
            job = read(RAW / (key + "-lu") / "done.json")["job"]
            env = environment(job["threads"], job["mode"], job["path"])
            env.update(TMP=str(tmp), TEMP=str(tmp), TMPDIR=str(tmp))
            subprocess.run(
                [sys.executable, "-B", str(Path(__file__).resolve()), "--one", key],
                env=env,
                cwd=setup_job(job) / "tools" / "GHOST" / "ghost_backend",
                check=True,
            )
        results = read(dest / "sensitivity.json")
        all_refs.extend(results["measurements"])
        all_results.extend(results["errors"])
        for measurement in results["measurements"]:
            tag = measurement["tag"]
            with np.load(dest / (tag + ".npz"), allow_pickle=False) as values:
                lines = []
                vectors = dict(values)
                for i in range(measurement["n"]):
                    line = dict(index=i)
                    for k, v in vectors.items():
                        line[k + "_re"] = v[i].real
                        line[k + "_im"] = v[i].imag
                    lines.append(line)
            write(OUTPUT + tag, lines, zipped=True)
    write(OUTPUT + "reference", all_refs)
    write(OUTPUT + "fields", all_results)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--one", choices=CASES + SMALL)
    cli.add_argument("--coarse", action="store_true")
    args = cli.parse_args()
    if args.coarse or args.one in SMALL:
        CASES = SMALL
        ANGLES = SMALL_ANGLES
        OUTPUT = "roundoff56/"
        VARIANTS = SMALL_VARIANTS
    if args.one:
        if args.one in SMALL:
            from coarse_windows import fixture

            fixture()
        one(args.one)
    else:
        with (RAW / "campaign.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            run()
