"""Strict reduction from the private job folders. Discard no completed pairs."""

import csv
import math

from config import LIMIT, POL, read

MIB = 2**20


def activity(folder, d):
    with (folder / "samples.csv").open(encoding="utf8", newline="") as f:
        a = list(csv.DictReader(f))
    assert len(a) == d["samples"] > 2
    ts = [float(x["offset_s"]) for x in a]
    cpu = [float(x["cpu_s"]) for x in a]
    assert all(0 <= i < j <= d["wall_s"] for i, j in zip(ts, ts[1:]))
    assert max(int(x["peak_rss"]) for x in a) <= d["rss_peak"]
    assert max(int(x["peak_commit"]) for x in a) / MIB <= d["peak_commit_MiB"]
    assert cpu[-1] <= d["cpu_s"] + 1e-6
    stats = {}
    for k, lim in (("flat_s", 0), ("low_s", 0.03125)):
        i = 0
        longest = 0
        for j, t in enumerate(ts):
            while cpu[j] - cpu[i] > lim:
                i += 1
            longest = max(longest, t - ts[i])
        stats[k] = longest
    return dict(
        **stats,
        max_sample_gap_s=max(j - i for i, j in zip(ts, ts[1:])),
        max_OS_threads=max(int(r["threads"]) for r in a),
    )


def get(a, keys):
    return {k: a.get(k) for k in keys.split()}


def detail(d, meta):
    out = []
    for p in POL:
        a = meta["channel_metadata"][p]
        f = a.get("compressed_factors") or []
        assert len(f) <= 1
        f = f[0] if f else {}
        h = f.get("compressed", {})
        pre = f.get("preconditioners", [])
        last = pre[-1] if pre else {}
        sweep = a.get("sweep_compression", [])
        assert len(sweep) == 1
        s = sweep[0]
        requested = "off" if d["profile"] == "lu" else d["rhs"]
        assert s["requested"] == requested and s["input_columns"] == d["count"]
        assert a["polynomial_degree"] == d["degree"] and (
            a["quality_gate"]["passed"] or d.get("diagnostic")
        )
        if requested == "off":
            assert s["solved_columns"] == d["count"] and s["accepted_batches"] == 0
        if h.get("operator") == "hmatrix":
            assert h["experiment"] == (
                "weighted" if d["mode"] == "weighted" else "standard"
            )
            assert (
                h["extended_cluster_limit"] == 1024
                and h["operator_error_limit"] == 1e-11
                and not h["projection_check"]
            )
            assert h["block_integrity"] and f["exact_sample_row_limit"] == LIMIT
            assert (
                h["scaled_sampled_row_error"] <= 1e-11
                and f["max_sampled_backward_error"] <= LIMIT
            )
            assert all(
                not b.get("construction", {}).get("forecast_discount_applied", False)
                for b in pre
            )
        event = dict(
            run=d["run"],
            pol=p,
            backend=a["linear_backend"],
            n=a["dense_largest_system"],
            factor_count=a["dense_factorization_count"],
            preconditioners=len(pre),
            inverse_bytes=last.get("bytes"),
            inverse_rank=last.get("max_rank"),
            maximum_inverse_rank=max((v.get("max_rank", 0) for v in pre), default=None),
            inverse_threads=last.get("inverse_blas_threads"),
            inverse_builder=last.get("inverse_builder"),
            local_dense_blocks=last.get("dense_fallbacks"),
            max_dense_block=last.get("largest_dense_fallback"),
            preconditioner_upgrade=f.get("preconditioner_upgrade"),
            solver_method=a["solver_method"],
            condition_limit=a["quality_gate"]["thresholds"]["condition_est_max"],
            gate_residual_limit=a["quality_gate"]["thresholds"]["residual_norm_max"],
            gate_constraint_limit=a["quality_gate"]["thresholds"][
                "constraint_residual_norm_max"
            ],
            gate_warning_limit=a["quality_gate"]["thresholds"]["warnings_max"],
            native_residual=a.get("residual_norm_max"),
            condition=a.get("condition_est_max"),
            **get(
                h,
                "compact_sampling operator hmatrix_fallback validation_rows validation_bytes sample_row_storage_bytes stored_bytes max_query_bytes storage_budget files disk_bytes unknowns experiment paired_density_sampling tolerance svd_fraction compression_scaling extended_cluster_limit max_rank mean_rank geometry_queries geometry_coefficients coefficient_fraction shared_query_targets near_coefficients retained_bytes near_bytes far_bytes dense_equivalent_bytes interaction_lists dense_interaction_lists direct_svd_lists scaled_sampled_row_error validation_seed sampled_rows projection_check sampled_row_error",
            ),
            **get(
                f,
                "exact_sample_row_limit max_probe_backward_error factorizations max_backward_error max_relative_residual max_sampled_backward_error max_probe_sampled_backward_error retained_before retained_checked_error retained_corrected_columns retained_corrected_batches backward_error_scope initial_preconditioner_tolerance solve_blas_threads solve_blas_policy rhs_batches gmres_columns max_refinements refinement_steps sheet_before sheet_checked_error sheet_corrected_columns sheet_corrected_batches sampled_rejection tightened_operator_tolerance coarse_rejection compact_preconditioner",
            ),
            **get(
                s,
                "support_qr_attempts support_rows_skipped sampled_basis_attempts sampled_basis_accepts requested input_columns solved_columns accepted_batches fallback_batches fallback_columns suspended_batches auto_suspended small_batches basis_restarts retained_basis_columns reused_basis_batches max_rhs_error max_reconstructed_backward_error",
            ),
        )
        event.update(
            gate=a["quality_gate"]["passed"], violations=a["quality_gate"]["violations"]
        )
        if h.get("operator") == "tiles" or ("tiles" in h and "operator" not in h):
            event["operator"] = "tiles"
            event["tile_detail"] = {
                k: v
                for k, v in h.items()
                if k not in event and not isinstance(v, (list, dict))
            }
        out.append(event)
    return out


def topology(fs):
    h = [v for v in fs if v.get("operator") == "hmatrix"]
    if not h:
        return {}
    shared = len(h) == 2 and all(v["shared_query_targets"] == 2 for v in h)

    def total(k):
        return sum(v[k] for v in h)

    a = dict(
        op_MiB=total("retained_bytes") / MIB,
        inv_MiB=total("inverse_bytes") / MIB,
        max_rank=max(v["max_rank"] for v in h),
        inv_rank=max(v["inverse_rank"] for v in h),
        shared=shared,
        storage_MiB=(total("retained_bytes") + total("inverse_bytes")) / MIB,
    )
    # The same joint geometry requests appear in both channel records.
    if (
        shared
        and len(set(v["geometry_coefficients"] for v in h)) == 1
        and not any(v["tightened_operator_tolerance"] for v in h)
    ):
        a.update(
            coefficients=h[0]["geometry_coefficients"], queries=h[0]["geometry_queries"]
        )
    if len(h) == 2 and all(v["shared_query_targets"] == 1 for v in h):
        a.update(
            coefficients=total("geometry_coefficients"),
            queries=total("geometry_queries"),
        )
    return a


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
        assert (
            channel["linear_backend"] == "cpu"
            and not channel["dense_mixed_precision_solve_count"]
        )
        assert cpu["precision"] == "double" and cpu["device"] == "cpu"
        assert ram["policy"] == mem[0]["policy"]
        tables["split_channels"].append(
            dict(
                run=label,
                pol=p,
                **get(cpu, "precision device batch_size"),
                **get(
                    ram,
                    "policy total_checks initial_available_gib initial_available_commit_gib",
                ),
                wall_seconds=channel["runtime_profile"]["wall_seconds"],
                sampled_peak=channel["runtime_profile"][
                    "sampled_peak_process_rss_bytes"
                ],
                capacity_changes=len(ram.get("commit_capacity_changes") or []),
            )
        )
    assert m["experimental_cpu"]["memory_estimates"] == [
        v for c in cpus for v in c["memory_estimates"]
    ]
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
            commit_capacity_changes=[
                v for r in mem for v in (r.get("commit_capacity_changes") or [])
            ],
        ),
        linear_algebra_execution=[
            v for c in channels for v in c["linear_algebra_execution"]
        ],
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
        assert (
            a["residual_storage"] == "disk" and a["handler"] == "ghost_reference_file"
        )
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
