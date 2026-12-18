"""Linear sensitivity of selected far fields to retained and operator residuals.

Independent projected functionals and transpose solves. Only diagnostic runs use this
observer. No corrections are applied. The delivered solutions must replay exactly.
"""

import argparse
import msvcrt
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from config import RAW, check, dump, environment, read, setup, setup_job
from tables import write

FOLDER = RAW / "field-trace"
CASES = {
    "coatSkewHighf1350": [("VV", 255)],
    "coatHighP3": [("VV", 271), ("HH", 11)],
    "coatHigh4": [("HH", 277)],
    "field1340t4": [("VV", 298)],
    "field1349t4": [("VV", 255)],
    "field1351t4": [("VV", 255)],
}


def gradient(loc, angle, n, f):
    import numpy as np
    from ghost_backend.twod import solver as rcs

    assert loc["project"] and loc["observation_angles"] is None
    assert loc["receive_cut"] is None
    mesh = loc["mesh"]
    size = len(mesh.nodes)

    def potential(y, pot, mask):
        obs = np.full(y.shape[1], float(angle))
        v = rcs._farfield_linear_density_many(
            mesh,
            y,
            loc["k0"],
            obs,
            pot,
            element_mask=mask,
            projection="matched",
            order=loc["order"],
            prepared_projection=None,
        )
        assert v.shape == (y.shape[1],)
        return v

    def project(x):
        data = x[:size] if loc["density_builder"] is None else loc["density_builder"](x)
        value = potential(data, loc["potential"], loc["element_mask"])
        if loc["second_potential"] is not None:
            fn = loc["second_density_builder"]
            data = x[size:] if fn is None else fn(x)
            value += potential(data, loc["second_potential"], loc["second_element_mask"])
        return value

    result = np.empty(n, dtype=complex)
    for a in range(0, n, 96):
        f.checkpoint()
        width = min(96, n - a)
        x = np.eye(n, width, k=-a, dtype=complex)
        result[a : a + width] = project(x)
    return result


def one(key):
    import numpy as np
    from scipy.linalg import solve

    import observer
    import worker
    from extract import fields
    from metrics import fetch

    if key.startswith(("coatHighN", "again56")):
        from coarse_windows import fixture

        fixture()
    prior = RAW / (key + "-lu")
    dest = FOLDER / key
    old = read(prior / "worker.json")
    j = old["job"].copy()
    inputs = j["sources"]
    j["sources"] = []
    assert j["storage"] == "memory"
    assert Path(worker.__file__).parent == Path(__file__).parent
    tree = check(setup_job(j))
    setup(tree)

    dest.mkdir(exist_ok=False)
    dump(dest / "job.json", dict(job=j))
    dense_original = observer.dense
    traced = []
    functional = []
    for label in inputs:
        assert read(RAW / label / "input.json") == read(prior / "input.json")
    reference = fields(prior.name)

    def resolve(event, b, f, y, angle, loc):
        ix = event["index"]
        p = event["pol"]
        ip = ("VV", "HH").index(p)
        i = angle - event["start"]
        peak = max(abs(reference[:, ip]))
        u = reference[angle, ip]
        n = len(f.a)
        lvec = gradient(loc, angle, n, f)
        f.checkpoint()
        # This response is complex linear. There is no conjugation of X.
        y0 = y[:, i]
        lu_value = lvec @ y0
        residual_y = b[:, i] - f.a @ y0
        assert abs(lu_value - u) / peak <= 2e-13, (lu_value, u, peak)
        z = solve(f.a.T, lvec, check_finite=True, assume_a="gen", overwrite_a=False, overwrite_b=False)
        f.checkpoint()
        residue = f.a.T @ z - lvec
        denominator = np.max(abs(f.a).sum(0)) * np.max(abs(z)) + np.max(abs(lvec))
        adjoint_error = max(abs(residue)) / denominator
        assert np.isfinite(z).all() and adjoint_error <= 1e-12
        functional.append(
            dict(
                case=key,
                lu=prior.name,
                pol=p,
                angle=angle,
                n=n,
                mesh=event["mesh"],
                peak=float(peak),
                reference_re=float(u.real),
                reference_im=float(u.imag),
                lu_projection_error=float(abs(lu_value - u) / peak),
                transpose_backward=float(adjoint_error),
                functional_l1=float(abs(lvec).sum()),
                sensitivity_l1=float(abs(z).sum()),
                max_response_index=int(abs(z).argmax()),
            )
        )
        for label in inputs:
            origin = RAW / label
            old_block = read(origin / "worker.json")["batches"][ix]
            assert old_block["mesh"] == event["mesh"] and old_block["start"] == event["start"]
            assert np.array_equal(fetch(origin, old_block, "b")[:, i], b[:, i])
            x = fetch(origin, old_block, "x")[:, i]
            retained = fetch(origin, old_block, "r")[:, i]
            e = fields(label)[angle, ip]
            raw = (e - u) / peak
            assert abs(lvec @ x - e) / peak <= 2e-13
            # Grouping one column here may round differently from a 256-column product.
            total = b[:, i] - f.a @ x
            op = total - retained
            vector = lvec @ (x - y0) / peak
            lu = z @ residual_y / peak
            keep = -(z @ retained) / peak
            change = -(z @ op) / peak
            result = dict(
                case=key,
                run=label,
                pol=p,
                angle=angle,
                peak=float(peak),
                peak_source_row=int((abs(z) * abs(op)).argmax()),
                max_operator_term=float(max(abs(z) * abs(op)) / peak),
                sum_abs_operator=float(abs(z * op).sum() / peak),
                sum_abs_retained=float(abs(z * retained).sum() / peak),
                backward_to_field_bound=float(
                    abs(z).sum() * (f.matrix_inf * abs(x).max() + abs(b[:, i]).max()) / peak
                ),
            )
            for name, v in dict(
                delivered=raw,
                projected=vector,
                lu=lu,
                retained=keep,
                operator=change,
                propagation_closure=vector - lu - keep - change,
                projection_closure=raw - vector,
                total_closure=raw - lu - keep - change,
            ).items():
                result.update(
                    {name: float(abs(v)), name + "_re": float(v.real), name + "_im": float(v.imag)}
                )
            assert np.isfinite(list(result.values())[5:]).all()
            traced.append(result)

    def audit(folder, spec, f, b, y, event):
        dense_original(folder, spec, f, b, y, event)
        for p, angle in CASES[key]:
            if event["pol"] != p or not event["start"] <= angle < event["start"] + event["count"]:
                continue
            caller = sys._getframe(2)
            try:
                assert caller.f_code.co_name == "_solve_fields"
                loc = caller.f_locals
                assert loc["factor"] is f
                assert float(loc["angles"][angle]) == float(angle)
                resolve(event, b, f, y, angle, loc)
                del loc
            finally:
                del caller

    with patch.object(observer, "dense", audit):
        worker.main(dest)
    new = read(dest / "worker.json")
    assert new["field_sha"] == old["field_sha"]
    for a, b in zip(old["batches"], new["batches"], strict=True):
        assert all(a[t] == b[t] for t in ("solution", "mesh", "rhs", "lu_physical", "lu_equilibrated"))
    assert len(functional) == len(CASES[key]) and len(traced) == len(functional) * len(inputs)
    dump(dest / "balance.json", dict(functional=functional, records=traced))
    print(
        key,
        "functionals",
        len(functional),
        "max closure",
        max(v["total_closure"] for v in traced),
        flush=True,
    )


def run():
    reports = []
    summary = []
    for key in CASES:
        folder = FOLDER / key
        if not (folder / "balance.json").is_file():
            tmp = FOLDER / "tmp"
            tmp.mkdir(parents=True, exist_ok=True)
            j = read(RAW / (key + "-lu") / "done.json")["job"]
            env = environment(j["threads"], j["mode"], j["path"])
            env.update(TMP=str(tmp), TEMP=str(tmp), TMPDIR=str(tmp))
            subprocess.run(
                [sys.executable, "-B", str(Path(__file__).resolve()), "--one", key],
                env=env,
                cwd=setup_job(j) / "tools" / "GHOST" / "ghost_backend",
                check=True,
            )
        result = read(folder / "balance.json")
        reports.extend(result["records"])
        summary.extend(result["functional"])
    write("field_trace/operators", reports)
    write("field_trace/functionals", summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--one")
    p.add_argument("--coarse", action="store_true")
    args = p.parse_args()
    if args.coarse or (args.one and args.one.startswith(("coatHighN", "again56"))):
        for n in (43, 44, 45):
            CASES[f"coatHighN{n}P3"] = [("VV", a) for a in (74, 274)]
        CASES["coatHighN50P3"] = [("HH", a) for a in (112, 139, 209, 230)]
        CASES["coatHighN51P3"] = [("HH", 7)]
        CASES["again56t4"] = [("HH", a) for a in (190, 192, 203)]
        CASES["coatHighN55P3"] = [("VV", 339), ("HH", 77), ("HH", 83), ("HH", 86)]
        CASES["coatHighN56P3"] = [("HH", k) for k in (68, 69, 221, 222, 268)]
    if args.one:
        one(args.one)
    else:
        with (RAW / "campaign.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            run()
