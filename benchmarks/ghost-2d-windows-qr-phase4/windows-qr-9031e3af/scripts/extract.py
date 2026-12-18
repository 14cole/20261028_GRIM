"""Extract solver and Windows counters, execution fingerprints and QR evidence."""

import hashlib
import json
import math
from collections import defaultdict

import numpy as np

from config import (
    LIB,
    LIMIT,
    MAIN,
    POL,
    PREV,
    RAW,
    environment,
    fingerprint_inputs,
    norm_sha,
    patched,
    read,
    setup_job,
)
from reference_links import checked_source
from resources import MIB, activity, detail, get, topology


def fields(name):
    folder = RAW / name
    a = np.load(folder / "fields.npy", allow_pickle=False)
    assert a.shape == (len(read(folder / "input.json")["angles"]), 2)
    assert a.dtype == np.complex128 and np.isfinite(a).all()
    assert hashlib.sha256(a.tobytes()).hexdigest() == read(folder / "done.json")["field"]
    return a


def sheet_events(tables, spec, w, grid, meta):
    """The sheet solve can call the same checker inside a basis/direct solve."""
    if spec["profile"] != "capture":
        return w
    expected = {}
    for p in POL:
        for item in meta["channel_metadata"][p].get("compressed_factors", []):
            if item.get("sheet_corrected_columns"):
                expected[p] = (item["sheet_corrected_columns"], item["sheet_corrected_batches"])
    if not expected:
        return w
    bs = [
        dict(
            b,
            all_check_calls=b["native_checks"],
            all_check_s=b["check_s"],
            correction_checks=0,
            correction_vectors=0,
            correction_check_s=0.0,
        )
        for b in w["batches"]
    ]
    primary = []
    for slot, r in enumerate(w["checks"]):
        ix = r["index"]
        b = bs[ix]
        p = b["pol"]
        basis = r["count"] != b["logical_count"]
        direct = not b["accepted_batches"] and not b["fallback_batches"]
        if p not in expected or not (basis or direct):
            primary.append(r)
            continue
        calls = [v for v in w["calls"] if v["index"] == ix]
        assert len(calls) == 1 and calls[0]["after_check"] and calls[0]["count"] == r["count"]
        assert b["accepted_batches"] == int(basis) and b["solved_columns"] == r["count"]
        assert not r["failures"] and max(r["checked"]) == r["max_error"] <= LIMIT
        assert len(r["checked"]) == r["count"] and b["before"] == b["after"]
        samples = r["sampled"] if r["sampled"] is not None else [None] * r["count"]
        for k, (v, x) in enumerate(zip(r["checked"], samples, strict=True)):
            assert 0 <= v <= LIMIT and (x is None or 0 <= x <= v)
            tables["sheet_checks"].append(
                dict(
                    run=spec["run"],
                    pol=p,
                    batch=ix,
                    slot=slot,
                    kind="basis" if basis else "incident",
                    index=k,
                    angle=None if basis else grid[b["start"] + k],
                    checked=v,
                    sampled=x,
                )
            )
        b["native_checks"] -= 1
        b["correction_checks"] += 1
        b["correction_vectors"] += r["count"]
        b["check_s"] -= r["seconds"]
        b["correction_check_s"] += r["seconds"]
        if not b["native_checks"]:
            b["pre_rejection_s"] = None
    for p, (vectors, batches) in expected.items():
        assert sum(b["correction_vectors"] for b in bs if b["pol"] == p) == vectors
        assert sum(b["correction_checks"] for b in bs if b["pol"] == p) == batches
    assert len(primary) + sum(v[1] for v in expected.values()) == len(w["checks"])
    spec.update(correction_check_s=sum(b["correction_check_s"] for b in bs))
    return dict(w, batches=bs, checks=primary)


def events(tables, spec, w, grid):
    label = spec["run"]
    bs = w["batches"]
    for p in POL:
        parts = [b for b in bs if b["pol"] == p]
        assert [i for b in parts for i in range(b["start"], b["start"] + b["count"])] == list(
            range(len(grid))
        )
        assert sum(b["logical_count"] for b in parts) == len(grid)
        assert len({b["mesh"] for b in parts}) == 1
        curs = defaultdict(int)
        for b in parts:
            assert bs[b["index"]] == b
            event = dict(run=label, **{k: v for k, v in b.items() if k not in ("checks", "sweep")})
            for k in ("support_qr_attempts", "support_rows_skipped"):
                val = b["sweep"].get(k, 0)
                event[k] = val - curs[k]
                assert event[k] >= 0
                curs[k] = val
            event.update(
                **get(
                    b["sweep"],
                    "max_rhs_error max_reconstructed_backward_error hint_probe hint_recorded",
                )
            )
            tables["batches"].append(event)
    for t in ("proposals", "qr", "calls"):
        for i, r in enumerate(w[t]):
            b = bs[r["index"]]
            a = dict(run=label, pol=b["pol"], slot=i, **r)
            if t == "proposals":
                a.update(full_rows=b["n"], skipped=b["n"] - r["rows"])
                assert a["skipped"] >= 0
                if a["skipped"]:
                    assert spec["path"] == "qr" and r["active_rows"] == r["rows"]
            if t == "qr":
                assert r["entries_exact"]
                a["omitted_vs_system"] = b["n"] - r["passed_rows"]
            tables[t].append(a)
    for i, r in enumerate(w["checks"]):
        b = bs[r["index"]]
        assert len(r["checked"]) == r["count"] == b["logical_count"]
        sampling = r["sampled"]
        if sampling is None:
            assert b["factor"] == "CompressedFactor"
            sampling = [None] * r["count"]
        else:
            assert len(sampling) == r["count"] and all(math.isfinite(x) for x in sampling)
        assert max(r["checked"]) == r["max_error"]
        assert r["failures"] == [t for t, x in enumerate(r["checked"]) if x > LIMIT]
        for k, (v, x) in enumerate(zip(r["checked"], sampling, strict=True)):
            assert math.isfinite(v) and (x is None or 0 <= x <= v)
            pos = b["start"] + k
            tables["native"].append(
                dict(
                    run=label,
                    pol=b["pol"],
                    batch=b["index"],
                    attempt=i,
                    position=pos,
                    angle=grid[pos],
                    checked=v,
                    sampled=x,
                    failed=int(v > LIMIT),
                )
            )
    spec["qr_calls"] = len(w["qr"])
    spec["proposals"] = len(w["proposals"])
    spec["narrowed"] = sum(bs[r["index"]]["n"] > r["rows"] for r in w["proposals"])
    spec["proposed_skips"] = sum(bs[r["index"]]["n"] - r["rows"] for r in w["proposals"])
    spec["checked_batches"] = len(w["checks"])
    spec["checked_misses"] = sum(len(c["failures"]) for c in w["checks"])
    spec["retry_s"] = sum(b["retry_s"] for b in bs)
    spec["rejected_s"] = sum((b["pre_rejection_s"] or 0) for b in bs if b["fallback_batches"])
    spec["check_s"] = sum(b["check_s"] for b in bs)
    spec["qr_lapack_s"] = sum(r["qr_s"] for r in w["qr"])
    spec["observed_basis_s"] = sum(r["qr_stage_s"] for r in w["proposals"])
    spec["hash_x"] = hashlib.sha256(json.dumps([b["solution"] for b in bs]).encode()).hexdigest()
    spec["hash_b"] = hashlib.sha256(json.dumps([b["rhs"] for b in bs]).encode()).hexdigest()


def independent_metadata(m, label, j, tables):
    """Fold existing per-channel diagnostics into the split LU process record."""
    assert j["profile"] == "lu" and m["independent_dense_channels"]
    channels = [m["channel_metadata"][p] for p in POL]
    mem = [c["memory_accounting"] for c in channels]
    profiles = [c["runtime_profile"] for c in channels]
    cpus = [c["experimental_cpu"] for c in channels]
    for p, channel, ram, cpu in zip(POL, channels, mem, cpus, strict=True):
        assert channel["quality_gate"]["passed"] and channel["condition_est_computed"]
        assert channel["execution_threads"] == m["execution_threads"]
        assert channel["execution_options"] == m["execution_options"]
        assert channel["linear_backend"] == "cpu" and not channel["dense_mixed_precision_solve_count"]
        assert cpu["precision"] == "double" and cpu["device"] == "cpu"
        assert ram["policy"] == mem[0]["policy"]
        tables["split_channels"].append(
            dict(
                run=label,
                pol=p,
                **get(cpu, "precision device batch_size"),
                **get(ram, "policy total_checks initial_available_gib initial_available_commit_gib"),
                wall_seconds=channel["runtime_profile"]["wall_seconds"],
                sampled_peak=channel["runtime_profile"]["sampled_peak_process_rss_bytes"],
                capacity_changes=len(ram.get("commit_capacity_changes") or []),
            )
        )
    assert m["experimental_cpu"]["memory_estimates"] == [v for c in cpus for v in c["memory_estimates"]]
    calls = {}
    for k, v in m["runtime_profile"]["stage_seconds"].items():
        assert v == math.fsum(prof["stage_seconds"].get(k, 0) for prof in profiles)
        calls[k] = sum(prof["stage_calls"].get(k, 0) for prof in profiles)
    # First observation is VV at entry. Aggregate work, peak and change counts are process-wide.
    return dict(
        m,
        runtime_profile=dict(m["runtime_profile"], stage_calls=calls),
        memory_accounting=dict(
            mem[0],
            total_checks=sum(r["total_checks"] for r in mem),
            commit_capacity_changes=[v for r in mem for v in (r.get("commit_capacity_changes") or [])],
        ),
        linear_algebra_execution=[v for c in channels for v in c["linear_algebra_execution"]],
        experimental_cpu=dict(
            m["experimental_cpu"],
            precision=cpus[0]["precision"],
            device=cpus[0]["device"],
            batch_size=max(c["batch_size"] for c in cpus),
            kernel_tables=[v for c in cpus for v in c["kernel_tables"]],
        ),
    )


def mapped_storage(folder, spec, plans, tables):
    path = folder / "mapping.json"
    data = read(path)
    assert [a["pol"] for a in data] == list(POL)
    for a in data:
        n = a["n"]
        assert n == spec["dofs"] and a["buffer_bytes"] == n * n * 16
        assert a["residual_storage"] == "disk" and a["handler"] == "ghost_reference_file"
        assert a["released"] and a["matrix_charged_in_full"]
        assert any(
            p["matrix_bytes"] == a["buffer_bytes"]
            and p["peak_bytes"] == a["admission_bytes"]
            and p["temporary_disk_bytes"] == a["original_spool_bytes"]
            and not p["paired_assembly"]
            and p["phase_bytes"]["assembly"] == a["assembly_forecast_bytes"]
            for p in plans
        )
        assert a["admission_bytes"] >= a["assembly_forecast_bytes"] >= n * n * 16
        tables["mappings"].append(dict(run=spec["run"], **a))
    spec["mapped_bytes"] = max(a["buffer_bytes"] for a in data)


def validate_inputs(j, d, expected):
    if d["inputs"] == expected:
        return "base"
    from tiled import adapter as choose

    adapter = choose(j)
    root = RAW / adapter
    aux = read(root / "frozen.json")
    files = ["cases.py"] + (["observer.py"] if adapter.startswith("tile_") else [])
    for name in files:
        assert aux[name] == norm_sha(root / "scripts" / name)
    assert d["inputs"] == dict(expected, **{k: aux[k] for k in files})
    return adapter


def reduce_runs(jobs, partial=False):
    tables = defaultdict(list)
    env = {}
    run_ids = set()
    seen = {}
    stamps = {k: fingerprint_inputs(k) for k in (False, True)}
    for j in jobs:
        label = j["label"]
        assert label not in run_ids
        folder = RAW / label
        if partial and not (folder / "done.json").is_file():
            continue
        run_ids.add(label)
        d = read(folder / "done.json")
        m = read(folder / "meta.json")
        w = read(folder / "worker.json")
        native = read(folder / "native.json")
        assert (
            d["job"] == j == w["job"]
            and d["exit"] == 0
            and d["revision"] == MAIN
            and d["evidence"] == PREV
        )
        assert native["pid"] == w["pid"] == d["pid"]
        assert (
            native["potential"] == "standard" and native["limit"] == LIMIT and native["cutoff"] == 1024
        )
        assert native["sha256"] == LIB and native["op_limit"] == 1e-11
        expected = stamps[patched(j["path"])]
        adapter = validate_inputs(j, d, expected)
        assert native["sweep_hash"] == norm_sha(
            setup_job(j) / "tools/GHOST/ghost_backend/linalg/sweep.py"
        )
        env0 = environment(j["threads"], j["mode"], j["path"])
        assert all(v == env0[k] for k, v in d["env"].items())
        assert ("GHOST_HMATRIX_SUPPORT_QR" in d["env"]) == patched(j["path"])
        assert (d["env"]["GHOST_HMATRIX_COATING_ACCURACY"], d["env"]["GHOST_HMATRIX_EXPERIMENT"]) == (
            "tight" if j["mode"] == "tight" else "standard",
            "weighted" if j["mode"] == "weighted" else "standard",
        )
        assert d["env"]["GHOST_2D_COATING_POTENTIAL"] == "standard"
        assert m["quality_gate"]["passed"] and m["condition_est_computed"]
        assert m["polarization_mapping"] == {"VV": "TE", "HH": "TM"}
        assert m["mirror_factors"] == {"VV": [], "HH": []}
        if j.get("separate"):
            m = independent_metadata(m, label, j, tables)
        opt = m["execution_options"]
        n = j["threads"]
        requested = read(folder / "options.json")
        assert opt == requested or (
            j.get("disk") and dict(opt, angle_batch_size=requested["angle_batch_size"]) == requested
        )
        assert opt["angle_batch_size"] <= requested["angle_batch_size"] == min(256, j["width"])
        assert m["experimental_cpu"]["batch_size"] <= requested["angle_batch_size"]
        assert opt["assembly_threads"] == opt["blas_threads"] == n and opt["basis_order"] == j["degree"]
        assert m["execution_threads"] == dict(assembly=n, blas=n)
        assert opt["factorization"] == ("dense" if j["profile"] == "lu" else "compressed")
        assert opt["rhs_compression"] == ("off" if j["profile"] == "lu" else j["rhs"])
        assert w["snapshot"] == read(folder / "input.json")["snapshot_sha256"]
        source = read(folder / "input.json")
        grid = source["angles"]
        assert len(set(grid)) == len(grid) == 361
        if j["profile"] != "plain":
            count = sum(b["logical_count"] > 0 for b in w["batches"])
            if j["width"] == 361 and j["profile"] == "capture":
                assert [b["logical_count"] for b in w["batches"]] == [361, 0, 361, 0]
            else:
                assert count == len(w["batches"])
            assert m["runtime_profile"]["stage_calls"]["rhs_compression"] == count
        fields(label)
        assert w["backend"] == d["backend"] == m["linear_backend"]
        assert m["runtime_profile"]["sampled_peak_process_rss_bytes"] <= d["rss_peak"]
        assert math.isclose(d["cpu_s"], d["user_s"] + d["system_s"])
        assert d["rss_peak"] / MIB == d["peak_MiB"]
        memory = m["memory_accounting"]
        assert (
            m["experimental_cpu"]["precision"] == "double" and m["experimental_cpu"]["device"] == "cpu"
        )
        for pol in POL:
            for f in m["channel_metadata"][pol].get("compressed_factors", []):
                obs = f.get("memory_forecast_observation")
                if not obs:
                    continue
                build = obs.get("construction") or {}
                comp = obs.get("construction_comparison") or {}
                assert not any(
                    rec.get("forecast_discount_applied", False) for rec in (obs, build, comp)
                )
                h = f["compressed"]
                if h.get("operator") == "hmatrix":
                    assert obs["operator_actual_bytes"] == h["retained_bytes"]
                    assert obs["inverse_actual_bytes"] == f["preconditioners"][-1]["bytes"]
                tables["forecast_observations"].append(
                    dict(
                        run=label,
                        pol=pol,
                        **get(
                            obs,
                            "mode forecast_discount_applied unknowns operator_forecast_bytes operator_actual_bytes inverse_forecast_bytes inverse_actual_bytes construction_forecast_bytes",
                        ),
                        **get(
                            build,
                            "checks live_checks reused_observations largest_increment_bytes peak_accounted_build_bytes sampled_process_growth_bytes process_samples_exclusive",
                        ),
                        **get(comp, "kind accounted_to_forecast_ratio accounted_exceeds_forecast"),
                    )
                )
        envkey = hashlib.sha256(json.dumps([opt, d["env"]], sort_keys=True).encode()).hexdigest()[:16]
        current = dict(options=opt, env=d["env"])
        assert env.setdefault(envkey, current) == current
        backend_pools = [
            p["num_threads"]
            for record in m["linear_algebra_execution"]
            for p in record.get("pools", [])
        ]
        assert all(0 < t <= n for t in backend_pools)
        kernel = m["experimental_cpu"]["kernel_tables"]
        used = [x for x in kernel if x.get("used")]
        spec = dict(
            run=label,
            gpu_count=m["dense_gpu_solve_count"],
            cpu_count=m["dense_cpu_solve_count"],
            tables_used=len(used),
            tables_unused=len(kernel) - len(used),
            table_backends=" ".join(sorted({x.get("evaluation_backend", "unspecified") for x in used})),
            table_build_s=sum(x.get("build_seconds", 0) for x in used),
            **get(
                j,
                "key profile case threads freq degree width storage order variant rhs mode path side group pair repeat sequence contrast ref phase",
            ),
            adapter=adapter,
            settings=envkey,
            experiment=int(patched(j["path"])),
            sweep_source=native["sweep_hash"],
            same_order=w["output_order_equal"],
            dofs=w["dofs"],
            panels=m["panel_count"],
            snapshot=w["snapshot"],
            actual_rhs=opt["rhs_compression"],
            backend=m["linear_backend"],
            batch_size=opt["angle_batch_size"],
            setup_s=w["begin"] - d["start_timer"],
            shutdown_s=d["wall_s"] - (w["end"] - d["start_timer"]),
            solver_s=w["solver_s"],
            solver_cpu_s=w["solver_cpu_s"],
            observer_s=w["observer_s"],
            cpu_cores=d["cpu_s"] / d["wall_s"],
            max_blas=max(backend_pools, default=None),
            min_blas=min(backend_pools, default=None),
            warning_count=m["warning_count"],
            mesh_convergence_certified=m["mesh_convergence_certified"],
            junction_limited=m.get("junction_limited"),
            memory_policy=memory["policy"],
            live_checks=memory["total_checks"],
            raw_phase_peak_MiB=m["runtime_profile"]["sampled_peak_process_rss_bytes"] / MIB,
            initial_available_MiB=memory["initial_available_gib"] * 1024,
            initial_commit_MiB=(
                memory["initial_available_commit_gib"] * 1024
                if memory.get("initial_available_commit_gib") is not None
                else None
            ),
            capacity_changes=len(memory.get("commit_capacity_changes") or []),
            control_condition=m["condition_est_max"],
            native_residual=m["residual_norm_max"],
            quality_gate=m["quality_gate"]["passed"],
            **get(
                d,
                "start end wall_s cpu_s user_s system_s peak_MiB peak_commit_MiB peak_private_sample_MiB free_low_MiB other_pct samples overlay field capture same_field scratch_peak scratch_final faults",
            ),
            **activity(folder, d),
        )
        assert d["field"] == w["field_sha"]
        assert min(spec["setup_s"], spec["shutdown_s"]) >= 0
        if j["profile"] != "plain":
            events(tables, spec, sheet_events(tables, spec, w, grid, m), grid)
        else:
            assert not w["batches"] and w["observer_s"] == 0
            c = read(RAW / j["capture"] / "done.json")
            assert all(
                j[k] == c["job"][k]
                for k in ("case", "mode", "freq", "threads", "width", "order", "degree", "path", "rhs")
            )
            assert d["same_field"] == (d["field"] == c["field"])
            assert (
                checked_source(RAW, j["ref"], j["capture"])
                in read(RAW / j["ref"] / "done.json")["job"]["sources"]
            )
        assert label not in seen
        seen[label] = 1
        fs = detail(spec, m)
        for a, p in zip(fs, POL, strict=True):
            sw = m["channel_metadata"][p]["sweep_compression"][0]
            if a["backend"] == "cpu_compressed" and not a.get("operator"):
                h = m["channel_metadata"][p]["compressed_factors"][0]["compressed"]
                assert h["tiles"] >= h["compressed_tiles"] >= 0
                assert h["tile_integrity"] and h["retained_bytes"] == a["retained_bytes"]
                a.update(
                    operator="tiles",
                    **{
                        k: h.get(k)
                        for k in (
                            "tiles",
                            "compressed_tiles",
                            "tile_integrity",
                            "row_error_bound",
                            "compression",
                            "dropped_routes",
                            "reused_admission_tiles",
                        )
                    },
                )
            a.update({k: sw.get(k, 0) for k in ("support_qr_attempts", "support_rows_skipped")})
            if j["path"] != "qr":
                assert a["support_qr_attempts"] == a["support_rows_skipped"] == 0
        tables["factors"].extend(fs)
        spec.update(topology(fs))
        if fs and all(a.get("operator") == "tiles" for a in fs):
            op = sum(a["retained_bytes"] for a in fs)
            inv = sum(a["inverse_bytes"] for a in fs)
            spec.update(
                op_MiB=op / MIB,
                inv_MiB=inv / MIB,
                storage_MiB=(op + inv) / MIB,
                inv_rank=max(a["inverse_rank"] for a in fs),
                tile_channel_coefficients=sum(a["geometry_coefficients"] for a in fs),
                tile_channel_queries=sum(a["geometry_queries"] for a in fs),
            )
        for k in "support_qr_attempts support_rows_skipped factor_count accepted_batches fallback_batches fallback_columns suspended_batches small_batches basis_restarts solved_columns gmres_columns refinement_steps sheet_corrected_columns local_dense_blocks".split():
            spec[k] = sum(v.get(k) or 0 for v in fs)
        if j["profile"] != "plain":
            assert spec["support_qr_attempts"] == spec["narrowed"]
            assert spec["support_rows_skipped"] == spec["proposed_skips"]
        spec.update(
            rebuilt=sum(v.get("tightened_operator_tolerance") is not None for v in fs),
            backend_fallbacks=sum(bool(v.get("hmatrix_fallback")) for v in fs),
            extra_inverse_builds=sum(max(v["preconditioners"] - 1, 0) for v in fs),
        )
        rt = m["runtime_profile"]
        st = rt["stage_seconds"]
        for k, v in st.items():
            tables["stages"].append(dict(run=label, stage=k, calls=rt["stage_calls"][k], seconds=v))
        spec.update(
            stage_clock_s=rt["wall_seconds"],
            assembly_source=next(
                (k for k in ("compressed_assembly", "hmatrix_assembly") if k in st), None
            ),
        )
        spec.update(
            operators_s=st.get("operators"),
            assembly_s=st.get(spec["assembly_source"]),
            hmatrix_s=st.get("hmatrix_assembly"),
            factor_s=st.get("factorization"),
            angular_s=st.get("rhs_compression"),
            linear_s=st.get("linear_solve"),
            condition_s=st.get("condition_estimation"),
            excitation_s=st.get("excitation"),
            projection_s=st.get("far_field"),
        )
        plans = [v for v in m["experimental_cpu"]["memory_estimates"] if "model" in v]
        for idx, p in enumerate(plans):
            tables["plans"].append(
                dict(
                    run=label,
                    index=idx,
                    **get(
                        p,
                        "model peak_bytes paired_assembly system_dofs matrix_bytes angle_batch_size residual_storage operator_bytes resident_operator_bytes inverse_ceiling_bytes assembly_workspace_bytes storage_limit_bytes temporary_disk_bytes projection_cache_bytes coefficients inverse_rank forecast_is_hard_limit phase_bytes",
                    ),
                )
            )
        spec["forecast_MiB"] = max((v["peak_bytes"] / MIB for v in plans), default=None)
        spec["planned_scratch"] = max((a.get("temporary_disk_bytes") or 0 for a in plans), default=0)
        spec["mapped_bytes"] = 0
        if j.get("mapped"):
            mapped_storage(folder, spec, plans, tables)
        spec["scratch_plus_mapping_sampled"] = spec["mapped_bytes"] + spec["scratch_peak"]
        tables["runs"].append(spec)
        if m.get("warnings"):
            tables["warnings"].append(dict(run=label, warnings=m["warnings"]))
    if not partial:
        assert len(run_ids) == len(jobs)
    return tables, env
