"""Cross-check the Windows job directories and produce portable performance and angular records."""

import collections
import hashlib
import math

import numpy as np

from config import (
    FIELD,
    LIMIT,
    LIB,
    MAIN,
    POL,
    PREV,
    RAW,
    ROOT,
    environment,
    fingerprint_inputs,
    norm_sha,
    read,
    setup_job,
)
from resources import (
    MIB,
    activity,
    detail,
    get,
    topology,
    independent_metadata,
    mapped_storage,
)
from tables import OUT, write
from columns import fields

SYSTEM = (
    "start end wall_s cpu_s user_s system_s peak_MiB peak_commit_MiB peak_private_sample_MiB "
    "free_low_MiB other_pct samples overlay scratch_peak scratch_final faults"
)
SUMS = (
    "support_qr_attempts support_rows_skipped factor_count accepted_batches fallback_batches "
    "fallback_columns suspended_batches small_batches basis_restarts solved_columns gmres_columns "
    "refinement_steps retained_corrected_columns retained_corrected_batches sheet_corrected_columns "
    "sheet_corrected_batches local_dense_blocks"
).split()
TIMES = {
    "operators_s": "operators",
    "hmatrix_s": "hmatrix_assembly",
    "factor_s": "factorization",
    "angular_s": "rhs_compression",
    "linear_s": "linear_solve",
    "condition_s": "condition_estimation",
    "excitation_s": "excitation",
    "projection_s": "far_field",
    "validation_s": "hmatrix_validation",
}
FROZEN = fingerprint_inputs()


def complete():
    found = {}
    for path in sorted((ROOT / "plans").glob("*.json")):
        for j in read(path):
            name = j["label"]
            if not (RAW / name / "done.json").is_file():
                continue
            if name in found:
                assert found[name] == j
                continue
            found[name] = j
            yield path.stem, j


def process(j, phase, tables):
    name = j["label"]
    folder = RAW / name
    d = read(folder / "done.json")
    assert (
        j == d["job"]
        and d["exit"] == 0
        and d["revision"] == MAIN
        and d["evidence"] == PREV
    )
    assert d["inputs"] == FROZEN
    assert (
        math.isclose(d["cpu_s"], d["user_s"] + d["system_s"])
        and d["peak_MiB"] == d["rss_peak"] / MIB
    )
    env = environment(j)
    assert all(v == env[k] for k, v in d["env"].items())
    assert ("GHOST_HMATRIX_SUPPORT_QR" in d["env"]) == (j["arm"] == "Q")
    assert ("GHOST_HMATRIX_EXPERIMENT" in d["env"]) == (j["mode"] == "weighted")
    assert d["env"]["GHOST_2D_COATING_POTENTIAL"] == "standard"
    proc = dict(
        process=name,
        phase=phase,
        **get(j, "arm mode case threads profile repeat sequence contrast"),
        field_hash=d["field"],
        same_field=d.get("same_field"),
        **get(d, SYSTEM),
        **activity(folder, d),
    )
    tables["processes"].append(proc)
    if "steps" in j:
        intervals = read(folder / "intervals.json")
        assert len(intervals) == len(j["steps"]) == 10
        saved = []
        for step, interval in zip(j["steps"], intervals, strict=True):
            assert interval["freq"] == step["freq"]
            key = name + "/" + step["label"]
            child = observation(step, key, d, proc, tables, interval)
            assert child["field_hash"] == interval["field"]
            saved.append(child)
        assert (
            hashlib.sha256(
                np.stack(
                    [
                        np.load(folder / x["label"] / "fields.npy", allow_pickle=False)
                        for x in j["steps"]
                    ]
                ).tobytes()
            ).hexdigest()
            == d["field"]
        )
        assert d["same_field"] == all(x["same_field"] for x in saved)
    else:
        observation(j, name, d, proc, tables)


def observation(j, name, d, proc, tables, interval=None):
    folder = RAW / name
    m = read(folder / "meta.json")
    w = read(folder / "worker.json")
    native = read(folder / "native.json")
    assert j == w["job"] and native["pid"] == w["pid"] == d["pid"]
    assert (
        native["potential"] == "standard"
        and native["limit"] == LIMIT
        and native["cutoff"] == 1024
    )
    assert native["sha256"] == LIB and native["op_limit"] == 1e-11
    assert native["sweep_hash"] == norm_sha(
        setup_job(j) / "tools/GHOST/ghost_backend/linalg/sweep.py"
    )
    assert m["quality_gate"]["passed"] == w["gate"] and m["condition_est_computed"]
    assert w["gate"] or j.get("diagnostic")
    assert m["polarization_mapping"] == {"VV": "TE", "HH": "TM"} and m[
        "mirror_factors"
    ] == {"VV": [], "HH": []}
    if j.get("separate"):
        m = independent_metadata(m, name, j, tables)
    opt = m["execution_options"]
    req = read(folder / "options.json")
    assert opt == req or (
        j.get("disk") and dict(opt, angle_batch_size=req["angle_batch_size"]) == req
    )
    assert opt["angle_batch_size"] <= req["angle_batch_size"] == j["width"]
    exp = m["experimental_cpu"]
    assert exp["batch_size"] <= j["width"]
    n = j["threads"]
    assert (
        opt["assembly_threads"] == opt["blas_threads"] == n
        and opt["basis_order"] == j["degree"]
    )
    assert m["execution_threads"] == dict(assembly=n, blas=n)
    assert opt["factorization"] == ("dense" if j["profile"] == "lu" else "compressed")
    assert opt["rhs_compression"] == j["rhs"]
    assert (
        exp["precision"] == "double"
        and exp["device"] == "cpu"
        and not m.get("dense_gpu_solve_count")
    )
    src = read(folder / "input.json")
    assert src["snapshot_sha256"] == w["snapshot"]
    assert src["angles"] == list(range(j["start"], j["start"] + j["count"]))
    assert w["backend"] == m["linear_backend"]
    rt = m["runtime_profile"]
    assert rt["sampled_peak_process_rss_bytes"] <= d["rss_peak"]
    if interval:
        a = np.load(folder / "fields.npy", allow_pickle=False)
        assert a.dtype == np.complex128 and a.shape == (361, 2) and np.isfinite(a).all()
        assert hashlib.sha256(a.tobytes()).hexdigest() == w["field_sha"]
    else:
        a = fields(name)
        assert w["field_sha"] == d["field"] and w["backend"] == d["backend"]
    same = None
    if j["profile"] == "plain":
        assert (
            w["batches"] == w["qr"] == w["refinements"] == [] and j.get("seed") is None
        )
        other = fields(j["capture"])
        assert read(RAW / j["capture"] / "input.json") == src
        same = read(RAW / j["capture"] / "done.json")["field"] == w["field_sha"]
        if not interval:
            assert same == d["same_field"]
        ref = j.get("ref") or f"app{int(j['freq'])}t4-lu"
        ref_vec = fields(ref)
        for c, p in enumerate(POL):
            norm = float(np.max(abs(ref_vec[:, c])))
            changes = abs(a[:, c] - other[:, c]) / norm
            diff = abs(a[:, c] - ref_vec[:, c]) / norm
            if not same:
                # Retain all changed binary64 complex values, including signed zero.
                # Otherwise the capture already supplies those exact bytes.
                clean = np.ascontiguousarray(a[:, c]).view(np.uint64).reshape(-1, 2)
                prior = np.ascontiguousarray(other[:, c]).view(np.uint64).reshape(-1, 2)
                for i in np.flatnonzero(np.any(clean != prior, axis=1)):
                    tables["timing/changed_fields"].append(
                        dict(
                            run=name,
                            pol=p,
                            angle=src["angles"][i],
                            real=float(a[i, c].real),
                            imag=float(a[i, c].imag),
                        )
                    )
            tables["plain_fields"].append(
                dict(
                    run=name,
                    pol=p,
                    capture=j["capture"],
                    lu=ref,
                    peak=norm,
                    equal=bool(np.array_equal(a[:, c], other[:, c])),
                    vs_capture_max=float(np.max(changes)),
                    vs_lu_max=float(np.max(diff)),
                    field_miss=int((diff > FIELD).sum()),
                )
            )
    else:
        assert rt["stage_calls"]["rhs_compression"] == len(w["batches"])
        assert all(c["logical_count"] == c["count"] > 0 for c in w["batches"])
    mem = m["memory_accounting"]
    pools = [
        r["num_threads"]
        for b in m.get("linear_algebra_execution", [])
        for r in b.get("pools", [])
    ]
    assert all(0 < x <= n for x in pools)
    system = (
        get(proc, SYSTEM + " flat_s low_s max_sample_gap_s max_OS_threads")
        if not interval
        else {}
    )
    spec = dict(
        run=name,
        process=proc["process"],
        phase=proc["phase"],
        **get(
            j,
            "arm mode case threads profile key freq degree width count rhs capture seed",
        ),
        **get(proc, "repeat sequence contrast"),
        forced_tiles=j.get("tiles", False),
        diagnostic=j.get("diagnostic", False),
        split=j.get("separate", False),
        backend=w["backend"],
        dofs=w["dofs"],
        panels=m.get("panel_count"),
        batch_size=exp["batch_size"],
        snapshot=w["snapshot"],
        actual_settings=opt,
        solver_s=w["solver_s"],
        solver_cpu_s=w["solver_cpu_s"],
        observer_s=w["observer_s"],
        cpu_cores=w["solver_cpu_s"] / w["solver_s"],
        max_blas=max(pools, default=None),
        min_blas=min(pools, default=None),
        warnings=m.get("warning_count"),
        converged=m.get("mesh_convergence_certified"),
        junction_limited=m.get("junction_limited"),
        memory_policy=mem["policy"],
        live_checks=mem["total_checks"],
        sampled_peak_MiB=rt["sampled_peak_process_rss_bytes"] / MIB,
        initial_available_MiB=mem["initial_available_gib"] * 1024,
        initial_commit_MiB=mem["initial_available_commit_gib"] * 1024,
        capacity_changes=len(mem.get("commit_capacity_changes") or []),
        condition=m["condition_est_max"],
        native_residual=m["residual_norm_max"],
        quality_gate=w["gate"],
        field_hash=w["field_sha"],
        same_field=same,
        **system,
    )
    if interval:
        spec.update(
            step_s=interval["step_s"],
            cumulative_peak_MiB=interval["peak"] / MIB,
            cumulative_commit_MiB=interval["commit"] / MIB,
        )
    fs = detail(spec, m)
    tables["factors"].extend(fs)
    spec.update(topology(fs))
    if fs and all(v.get("operator") == "tiles" for v in fs):
        op = sum(v["retained_bytes"] for v in fs)
        inv = sum(v["inverse_bytes"] for v in fs)
        spec.update(
            op_MiB=op / MIB,
            inv_MiB=inv / MIB,
            storage_MiB=(op + inv) / MIB,
            inv_rank=max(v["inverse_rank"] for v in fs),
            tile_channel_coefficients=sum(v["geometry_coefficients"] for v in fs),
            tile_channel_queries=sum(v["geometry_queries"] for v in fs),
        )
    for k in SUMS:
        spec[k] = sum(v.get(k) or 0 for v in fs)
    spec.update(
        rebuilt=sum(v.get("tightened_operator_tolerance") is not None for v in fs),
        backend_fallbacks=sum(bool(v.get("hmatrix_fallback")) for v in fs),
        extra_inverse_builds=sum(max(v["preconditioners"] - 1, 0) for v in fs),
    )
    for pol in POL:
        for f in m["channel_metadata"][pol].get("compressed_factors", []):
            obs = f.get("memory_forecast_observation")
            if not obs:
                continue
            assert not any(
                x.get("forecast_discount_applied")
                for x in (
                    obs,
                    obs.get("construction") or {},
                    obs.get("construction_comparison") or {},
                )
            )
            h = f["compressed"]
            if h.get("operator") == "hmatrix":
                assert obs["operator_actual_bytes"] == h["retained_bytes"]
                assert obs["inverse_actual_bytes"] == f["preconditioners"][-1]["bytes"]
            tables["forecast"].append(
                dict(
                    run=name,
                    pol=pol,
                    **get(
                        obs,
                        "mode forecast_discount_applied unknowns operator_forecast_bytes operator_actual_bytes inverse_forecast_bytes inverse_actual_bytes construction_forecast_bytes",
                    ),
                )
            )
    stages = rt["stage_seconds"]
    for k, v in stages.items():
        tables["stages"].append(
            dict(run=name, stage=k, calls=rt["stage_calls"][k], seconds=v)
        )
    source = next(
        (k for k in ("compressed_assembly", "hmatrix_assembly") if k in stages), None
    )
    spec.update(
        stage_clock_s=rt["wall_seconds"],
        assembly_source=source,
        assembly_s=stages.get(source),
        **{k: stages.get(v) for k, v in TIMES.items()},
    )
    plans = [v for v in exp["memory_estimates"] if "model" in v]
    for i, p in enumerate(plans):
        tables["estimates"].append(
            dict(
                run=name,
                index=i,
                **get(
                    p,
                    "model peak_bytes paired_assembly system_dofs matrix_bytes angle_batch_size residual_storage operator_bytes resident_operator_bytes inverse_ceiling_bytes assembly_workspace_bytes storage_limit_bytes temporary_disk_bytes projection_cache_bytes coefficients inverse_rank forecast_is_hard_limit phase_bytes",
                ),
            )
        )
    spec["forecast_MiB"] = max((v["peak_bytes"] / MIB for v in plans), default=None)
    spec["planned_scratch"] = max(
        (a.get("temporary_disk_bytes") or 0 for a in plans), default=0
    )
    spec["mapped_bytes"] = 0
    if j.get("mapped"):
        mapped_storage(folder, spec, plans, tables)
    if j["profile"] != "plain":
        events(tables, spec, w, src["angles"])
    tables["runs"].append(spec)
    return spec


def events(tables, s, w, grid):
    name = s["run"]
    batches = w["batches"]
    for p in POL:
        assert [
            i
            for b in batches
            if b["pol"] == p
            for i in range(b["start"], b["start"] + b["count"])
        ] == list(range(len(grid)))
    for i, b in enumerate(batches):
        assert b["index"] == i and b["n"] == s["dofs"]
        data = {k: v for k, v in b.items() if k not in ("sweep", "checks")}
        tables["batches"].append(dict(run=name, start_angle=grid[b["start"]], **data))
    for section in ("proposals", "qr", "calls", "refinements", "checks", "tile_checks"):
        for no, r in enumerate(w[section]):
            b = batches[r["index"]]
            item = dict(run=name, event=no, pol=b["pol"], **r)
            if section == "checks":
                assert (
                    r["count"] == len(r["checked"])
                    and max(r["checked"]) == r["max_error"]
                )
                assert r["failures"] == [
                    i for i, e in enumerate(r["checked"]) if e > LIMIT
                ]
                if r["kind"] == "proposal":
                    assert len(r["checked"]) == b["count"]
                    item["angles"] = [grid[b["start"] + ix] for ix in r["failures"]]
            if section == "qr":
                assert r["entries_exact"] and r["passed_rows"] >= r["nonzero"]
            tables[section].append(item)
    if s["profile"] == "capture":
        s.update(
            checked_batches=sum(b["native_checks"] for b in batches),
            failed_checks=sum(b["failed_count"] for b in batches),
            retry_s=sum(b["retry_s"] for b in batches),
            rejected_s=sum(
                b["pre_rejection_s"] or 0 for b in batches if b["fallback_batches"]
            ),
            check_s=sum(b["check_s"] for b in batches),
            qr_s=sum(b["qr_s"] for b in w["qr"]),
            qr_stage_s=sum(b["qr_stage_s"] for b in w["proposals"]),
            correction_check_s=sum(v["seconds"] for v in w["refinements"]),
            corrected_only_s=sum(
                v["seconds"] for v in w["refinements"] if v["corrected"]
            ),
            basis_s=sum(v["seconds"] for v in w["calls"] if not v["full_width"]),
            proposals=len(w["proposals"]),
            versions_changed=sum(v["before"] != v["after"] for v in batches),
        )
        assert s["solved_columns"] == sum(v["solved_columns"] for v in batches)
        assert s["fallback_columns"] == sum(v["fallback_columns"] for v in batches)
        if s["arm"] == "R":
            assert (
                sum(v["count"] for v in w["refinements"] if v["corrected"])
                == s["retained_corrected_columns"] + s["sheet_corrected_columns"]
            )
    s.update(
        hash_x=hashlib.sha256(
            ",".join(b["solution"] for b in batches).encode()
        ).hexdigest(),
        hash_b=hashlib.sha256(",".join(b["rhs"] for b in batches).encode()).hexdigest(),
    )


def reduce_runs():
    output = collections.defaultdict(list)
    for phase, j in complete():
        try:
            process(j, phase, output)
        except Exception:
            print("Inspect", j["label"])
            raise
    return output


if __name__ == "__main__":
    results = reduce_runs()
    results.setdefault("timing/changed_fields", [])
    for k, a in results.items():
        write(
            k,
            a,
            OUT,
            columns=["run", "pol", "angle", "real", "imag"]
            if k == "timing/changed_fields"
            else None,
            zipped=k
            not in {
                "runs",
                "factors",
                "batches",
                "processes",
                "split_channels",
                "mappings",
            },
        )
        print(k, len(a))
