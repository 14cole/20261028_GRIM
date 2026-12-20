"""Run one native Windows GHOST solve. Always launched in a fresh process."""

import atexit
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import psutil

from config import (
    FITS,
    LIB,
    LIMIT,
    TREES,
    POL,
    dump,
    norm_sha,
    read,
    setup,
    setup_job,
)


def main(folder):
    proc = psutil.Process()
    dump(folder / "pid.tmp", dict(pid=proc.pid))
    (folder / "pid.tmp").rename(folder / "pid.json")

    @atexit.register
    def counters():
        dump(
            folder / "exit.json",
            dict(pid=proc.pid, cpu=proc.cpu_times()._asdict(), mem=proc.memory_info()._asdict()),
        )

    j = read(folder / "job.json")["job"]
    case, mode, n, rhs, profile = [j[k] for k in ("case", "mode", "threads", "rhs", "profile")]
    assert mode in FITS.values() and j["arm"] in TREES and profile in ("capture", "lu", "plain")
    dense = profile == "lu"
    tree = setup_job(j)
    g = setup(tree)
    assert Path.cwd() == g / "ghost_backend"
    import numpy as np
    from common import verify_native
    from ghost_backend.compressed import hmatrix
    from ghost_backend.execution.options import (
        coating_potential,
        direct_flux_enabled,
        execution_scope,
        hmatrix_experiment,
        hmatrix_projection_check,
        sheet_pairing,
    )
    from ghost_backend.linalg import sweep
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.twod.constants import DENSE_LINEAR_BACKWARD_ERROR_MAX
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d

    from cases import definition
    from observer import Observe

    assert hmatrix.EXTENDED_CLUSTER_LIMIT == 1024 and DENSE_LINEAR_BACKWARD_ERROR_MAX == LIMIT
    assert hmatrix.OPERATOR_ERROR_LIMIT == 1e-11 and hmatrix.TOLERANCE == 1e-12
    assert (
        not hmatrix_projection_check() and sheet_pairing() == "separate" and not direct_flux_enabled()
    )
    assert coating_potential() == "standard" and os.environ["GHOST_2D_MIRROR_LU"] == "0"
    assert hmatrix_experiment() == ("weighted" if mode == "weighted" else "standard")
    assert os.environ["GHOST_HMATRIX_COATING_ACCURACY"] == ("tight" if mode == "tight" else "standard")
    assert not dense or mode == "standard"
    native = verify_native(g)
    assert native["sha256"] == LIB
    assert all(
        Path(m.__file__).resolve().is_relative_to(g)
        for name, m in list(sys.modules.items())
        if name.startswith("ghost_backend.") and getattr(m, "__file__", None)
    )
    native.update(
        pid=proc.pid,
        affinity=proc.cpu_affinity(),
        cutoff=hmatrix.EXTENDED_CLUSTER_LIMIT,
        limit=LIMIT,
        op_limit=hmatrix.OPERATOR_ERROR_LIMIT,
        potential=coating_potential(),
    )
    dump(folder / "native.json", native)
    assert not dense or (mode == "standard" and rhs == "off")
    assert (os.environ.get("GHOST_HMATRIX_SUPPORT_QR") == "1") == (j["arm"] == "Q")
    assert (os.environ.get("GHOST_HMATRIX_MIN_UNKNOWNS") == "1000000") == bool(j.get("tiles"))
    if j.get("seed") is not None:
        from types import SimpleNamespace
        import random

        hmatrix.secrets = SimpleNamespace(randbits=random.Random(j["seed"]).getrandbits)
    if j.get("draws"):
        from types import SimpleNamespace

        stream = iter(j["draws"])

        def next_recorded(bits):
            assert bits == 63
            return next(stream)

        hmatrix.secrets = SimpleNamespace(randbits=next_recorded)
    native["sweep_hash"] = norm_sha(sweep.__file__)
    dump(folder / "native.json", native)
    s, base, opts, desc = definition(j)
    grid = desc["angles"]
    dump(folder / "input.json", desc)
    dump(folder / "options.json", opts)
    original = sweep.solve
    obs = Observe(folder, j, grid)
    obs.install()
    assert (sweep.solve is original) == (profile == "plain")
    args = dict(
        geometry_snapshot=s,
        frequencies_ghz=[j["freq"]],
        elevations_deg=grid,
        material_base_dir=base,
        geometry_units=desc["units"],
        compute_condition_number=True,
        strict_quality_gate=not j.get("diagnostic", False),
    )
    if case.startswith("air"):
        args.update(solver_method="auto", max_panels=100000)
    if j.get("separate"):
        assert dense
        from geometry import separate
    start = time.perf_counter()
    cpu = time.process_time()
    with execution_scope(opts, limit_blas=True), compact_samples(), linear_precision("double"):
        assert sweep.mode() == rhs and coating_potential() == "standard"
        result = (
            separate(args, folder, bool(j.get("mapped")))
            if j.get("separate")
            else solve_monostatic_rcs_2d(**args)
        )
    cpu = time.process_time() - cpu
    end = time.perf_counter()
    m = result["metadata"]
    dump(folder / "meta.json", json.loads(json.dumps(m, default=str), parse_constant=lambda _: None))
    assert m["quality_gate"]["passed"] or j.get("diagnostic", False)
    assert m["polynomial_degree"] == j["degree"]
    assert m["execution_threads"] == {"assembly": n, "blas": n}
    # A disk-backed LU can narrow the live batch under the existing memory rules.
    if m["execution_options"] != opts:
        assert (
            dense
            and j["disk"]
            and m["execution_options"]["angle_batch_size"] <= opts["angle_batch_size"]
        )
        assert dict(m["execution_options"], angle_batch_size=opts["angle_batch_size"]) == opts
    assert m["condition_est_computed"] and m["polarization_mapping"] == {"VV": "TE", "HH": "TM"}
    assert m["mirror_factors"] == {"VV": [], "HH": []}
    if dense:
        assert m["linear_backend"] == "cpu"
    samples = result["samples"]
    observed = [(v["theta_inc_deg"], v["polarization"]) for v in samples]
    lookup = {
        (v["theta_inc_deg"], v["polarization"]): complex(v["rcs_amp_real"], v["rcs_amp_imag"])
        for v in samples
    }
    ordered = [(a, p) for a in grid for p in POL]
    assert len(lookup) == len(samples) == len(ordered) and set(observed) == set(ordered)
    field = np.array([lookup[k] for k in ordered], dtype=np.complex128).reshape(len(grid), 2)
    assert np.isfinite(field).all()
    np.save(folder / "fields.npy", field, allow_pickle=False)
    assert obs.pos == (0 if profile == "plain" else len(grid) * 2) and obs.pending is None
    dump(
        folder / "worker.json",
        dict(
            job=j,
            begin=start,
            end=end,
            solver_s=end - start,
            solver_cpu_s=cpu,
            pid=proc.pid,
            snapshot=desc["snapshot_sha256"],
            output_order_equal=observed == ordered,
            batches=obs.batches,
            observer_s=obs.observe_s,
            qr=obs.qrs,
            proposals=obs.power,
            checks=obs.checks,
            refinements=obs.refinements,
            tile_checks=obs.sample_checks,
            gate=m["quality_gate"]["passed"],
            calls=obs.calls,
            field_sha=hashlib.sha256(field.tobytes()).hexdigest(),
            backend=m["linear_backend"],
            dofs=m["dense_largest_system"],
        ),
    )


def series(folder, j):
    import numpy as np

    proc = psutil.Process()
    dump(folder / "pid.tmp", dict(pid=proc.pid))
    (folder / "pid.tmp").rename(folder / "pid.json")

    @atexit.register
    def end_series():
        dump(
            folder / "exit.json",
            dict(pid=proc.pid, cpu=proc.cpu_times()._asdict(), mem=proc.memory_info()._asdict()),
        )

    setup(setup_job(j))
    from ghost_backend.linalg import sweep

    prev = (sweep.solve, sweep._sweep_qr, getattr(sweep, "_support_qr", None), sweep.la.qr)
    fields = []
    backends = []
    inputs = []
    steps = []
    for spec in j["steps"]:
        child = folder / spec["label"]
        child.mkdir()
        assert all(j[key] == spec[key] for key in ("arm", "mode", "threads", "profile", "rhs"))
        assert j["profile"] == "plain" and j.get("seed") is None and not j.get("draws")
        assert prev == (sweep.solve, sweep._sweep_qr, getattr(sweep, "_support_qr", None), sweep.la.qr)
        dump(child / "job.json", dict(job=spec))
        before = time.perf_counter()
        main(child)
        after = time.perf_counter()
        worker = read(child / "worker.json")
        assert worker["pid"] == proc.pid and worker["gate"]
        assert prev == (sweep.solve, sweep._sweep_qr, getattr(sweep, "_support_qr", None), sweep.la.qr)
        fields.append(np.load(child / "fields.npy", allow_pickle=False))
        backends.append(worker["backend"])
        inputs.append(read(child / "input.json"))
        m = proc.memory_info()
        steps.append(
            dict(
                freq=spec["freq"],
                start=before,
                end=after,
                step_s=after - before,
                peak=m.peak_wset,
                commit=m.peak_pagefile,
                field=worker["field_sha"],
            )
        )
        dump(folder / "intervals.json", steps)
    dump(folder / "input.json", inputs)
    data = np.stack(fields)
    assert data.shape == (len(fields), 361, 2)
    dump(
        folder / "worker.json",
        dict(
            job=j,
            pid=proc.pid,
            backend=",".join(backends),
            batches=[],
            field_sha=hashlib.sha256(data.tobytes()).hexdigest(),
            gate=True,
        ),
    )


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    job = read(dest / "job.json")["job"]
    if "steps" in job:
        series(dest, job)
    else:
        main(dest)
