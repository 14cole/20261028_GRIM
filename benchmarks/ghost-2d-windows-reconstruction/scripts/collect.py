"""Collect whitelisted evidence. Never copy raw GRIM, private traces, environment paths or solution vectors."""

import hashlib
import json
import sys
from collections import defaultdict
from itertools import groupby
from pathlib import Path

import numpy as np
from batches import rechecks, stats
from common import OUT, load, write
from fields import POL, MiB, compare, hash_field, read, table
from telemetry import (
    delta,
    incidents,
    inside,
    low_activity,
    pause_counters,
    period,
    plateaux,
    samples,
)


def factor_row(name, case, pol, factor):
    a = factor["compressed"]
    p = factor["preconditioners"][-1]
    h = a.get("operator") == "hmatrix"
    if h:
        assert a["extended_cluster_limit"] == 1024
        assert factor["max_sampled_backward_error"] <= 1.0e-12
    sweep = factor.get("sweep_compression", {})
    forecast = factor.get("memory_forecast_observation", {})
    assert not forecast.get("forecast_discount_applied")
    return dict(
        run=name,
        case=case,
        pol=pol,
        dofs=factor["unknowns"],
        operator=a.get("operator", "tile"),
        queries=a.get("geometry_queries"),
        coefficients=a.get("geometry_coefficients"),
        shared=a.get("shared_query_targets"),
        rank=a.get("max_rank"),
        inverse_rank=p.get("max_rank"),
        lists=a.get("interaction_lists"),
        operator_bytes=a.get("retained_bytes"),
        inverse_bytes=p["bytes"],
        sample_bytes=a.get("sample_row_storage_bytes"),
        operator_forecast=forecast.get("operator_forecast_bytes"),
        inverse_forecast=forecast.get("inverse_forecast_bytes"),
        scratch_bytes=a.get("spooled_bytes"),
        seed=a.get("validation_seed"),
        sample_rows=factor.get("sampled_rows"),
        sample_operator=a.get("sampled_row_error"),
        scaled_operator=a.get("scaled_sampled_row_error"),
        sampled=factor.get("max_sampled_backward_error"),
        backward=factor.get("max_backward_error"),
        relative=factor.get("max_relative_residual"),
        refinements=factor.get("refinement_steps"),
        solves=sweep.get("solved_columns"),
        retained=sweep.get("retained_basis_columns"),
        qr_frob=sweep.get("max_rhs_error"),
        initial_worst=sweep.get("max_reconstructed_backward_error"),
        accepted=sweep.get("accepted_batches"),
        fallback=sweep.get("fallback_batches"),
        sheet_checked=factor.get("sheet_checked_error"),
        sheet_before=factor.get("sheet_before"),
        sheet_corrected_columns=factor.get("sheet_corrected_columns", 0),
        sheet_corrected_batches=factor.get("sheet_corrected_batches", 0),
        hmatrix_fallback=a.get("hmatrix_fallback"),
    )


def compress(name, job, entries, rows):
    d = OUT / name
    batches = load(d / "batches.json")
    total = 0
    result = []
    for (case, ghz, x, m), interval in zip(entries, job["frequencies"], strict=True):
        assert ghz == interval["ghz"] and m["quality_gate"]["passed"]
        profile = m["runtime_profile"]

        def plans(record, pol):
            for observation, estimate in enumerate(
                record.get("experimental_cpu", {}).get("memory_estimates", [])
            ):
                yield pol, record.get("memory_accounting", {}), observation, estimate

        if m.get("independent_dense_channels"):
            entries_here = (
                entry for pol in POL for entry in plans(m["channel_metadata"][pol], pol)
            )
        else:
            entries_here = plans(m, None)
        for pol, accounting, index, plan in entries_here:
            if not plan.get("model") or "peak_bytes" not in plan:
                continue
            values = {
                k: plan.get(k)
                for k in (
                    "model",
                    "system_dofs",
                    "paired_assembly",
                    "peak_bytes",
                    "matrix_bytes",
                    "operator_bytes",
                    "inverse_ceiling_bytes",
                    "angle_batch_size",
                    "residual_storage",
                    "residual_storage_requested",
                    "temporary_disk_bytes",
                    "capacity_bytes",
                    "memory_recovery",
                    "assembly_tile",
                    "forecast_is_hard_limit",
                )
            }
            phases = plan.get("phase_bytes", {})
            rows["plans"].append(
                dict(
                    run=name,
                    case=case,
                    pol=pol,
                    observation=index,
                    **values,
                    assembly_bytes=phases.get("assembly"),
                    factor_bytes=phases.get("factorization"),
                    solve_bytes=phases.get("solve"),
                    initial_available_GiB=accounting.get("initial_available_gib"),
                    initial_commit_GiB=accounting.get("initial_available_commit_gib"),
                )
            )

        stages = profile["stage_seconds"]
        data = inside(rows["trace"], interval["start"], interval["end"])
        rows["telemetry"].append(period(name, case, interval, data))
        batch_rows = []
        for pol in POL:
            done = 0
            while done < 361:
                b = batches[total]
                assert b["start"] == done and b["position"] == ghz and b["number"] == total
                batch_rows.append(stats(name, case, pol, b, data))
                record = rechecks(name, case, pol, b)
                if record:
                    rows["rechecks"].append(record)
                done += b["count"]
                total += 1
            assert done == 361
        if job["profile"] == "timing":
            rows["batches"].extend(batch_rows)
        factors = m.get("compressed_factors", [])
        if factors:
            assert len(factors) == 2
            for pol, f in zip(POL, factors):
                assert (
                    m["channel_metadata"][pol]["compressed_factors"][0]["unknowns"] == f["unknowns"]
                )
                rows["factors"].append(factor_row(name, case, pol, f))
        result.append(
            dict(
                run=name,
                case=case,
                GHz=ghz,
                mode=job["mode"],
                profile=job["profile"],
                seconds=interval["seconds"],
                solver_s=profile["wall_seconds"],
                assembly_timer=next(
                    (k for k in ("compressed_assembly", "hmatrix_assembly") if k in stages), None
                ),
                assembly_s=stages.get("compressed_assembly", stages.get("hmatrix_assembly")),
                hmatrix_s=stages.get("hmatrix_assembly"),
                operators_s=stages.get("operators"),
                factor_s=stages.get("factorization"),
                angular_s=stages.get("rhs_compression"),
                linear_s=stages.get("linear_solve"),
                condition_s=stages.get("condition_estimation"),
                excitation_s=stages.get("excitation"),
                far_s=stages.get("far_field"),
                repairs_s=sum(b["repair_s"] for b in batch_rows),
                retry_s=sum(b["retry_s"] for b in batch_rows),
                failed=sum(b["attempted_bad"] for b in batch_rows),
                repaired=sum(b["fixed"] for b in batch_rows),
                retried=sum(b["full_retry"] for b in batch_rows),
                sampled_MiB=interval["sampled_MiB"],
                internal_MiB=profile["sampled_peak_process_rss_bytes"] / MiB,
                background_pct=interval["other_cpu_percent"],
                quality=m["quality_gate"]["passed"],
                backend=m["linear_backend"],
                degree=m.get("polynomial_degree"),
                panels=m.get("panel_count"),
                dofs=m["dense_largest_system"],
                residual=m.get("residual_norm_max"),
                condition=m.get("condition_est_max")
                if isinstance(m.get("condition_est_max"), (float, int))
                else None,
                hash=hash_field(x),
            )
        )
        warning = m.get("warnings", [])
        if warning:
            rows["warnings"].append(dict(run=name, case=case, warnings=warning))
    assert total == len(batches)
    return result


def pairs(work, series, links, rows):
    for link in links:
        a, b = link["control"], link["candidate"]
        if not (a in work and b in work):
            continue
        assert work[a]["mode"] == "stock" and work[a]["profile"] == work[b]["profile"] == "timing"
        assert work[a]["case"] == work[b]["case"]
        for x, y in zip(work[a]["periods"], work[b]["periods"], strict=True):
            assert x["case"] == y["case"] and x["dofs"] == y["dofs"]
            assert x["assembly_timer"] == y["assembly_timer"] and x["assembly_timer"]
            rows["pairs"].append(difference(a, b, link, x, y, "seconds", "sampled_MiB", x["case"]))
        rows["pairs"].append(
            difference(a, b, link, work[a], work[b], "wall_s", "peak_MiB", "process")
        )
        for case in series[a]:
            rows["matched_fields"].extend(compare(a, b, series[a][case], series[b][case], case))


def difference(a, b, link, x, y, time, mem, case):
    return dict(
        group=link["group"],
        control=a,
        candidate=b,
        mode=y["mode"],
        case=case,
        stock_s=x[time],
        candidate_s=y[time],
        delta_s=y[time] - x[time],
        pct=100 * (y[time] / x[time] - 1),
        assembly_delta_s=y["assembly_s"] - x["assembly_s"],
        factor_delta_s=y["factor_s"] - x["factor_s"],
        angular_delta_s=y["angular_s"] - x["angular_s"],
        stock_MiB=x[mem],
        candidate_MiB=y[mem],
        delta_MiB=y[mem] - x[mem],
    )


def coverage(work, series, references, specs):
    # Relate the actual timed, projection-on and attribution jobs to independent LU fields.
    # Matching a captured field does not certify the full coefficient vector of a separate run.
    seen = {}
    for name, values in series.items():
        profile = work[name]["profile"]
        if profile not in (
            "timing",
            "projection",
            "memory",
            "memory-norm",
            "diagnose",
            "admission",
        ):
            continue
        mode = work[name]["mode"]
        for case, field in values.items():
            reference = "air9" if case in ("air9w128", "air9w192") else case
            if reference not in references:
                continue
            if reference != case:
                assert all(
                    specs[case][k] == specs[reference][k]
                    for k in ("snapshot_sha256", "source_sha256", "degree", "units", "frequency")
                )
            job = references[reference]
            digest = hash_field(field)
            key = (case, mode, profile, digest)
            if key in seen:
                seen[key]["runs"] += 1
                continue
            d = series[job][reference]
            vv, hh = compare(job, name, d, field, case)
            sample = f"capture-{case}-{mode}"
            same = sample in series and np.array_equal(field, series[sample][case])
            seen[key] = dict(
                case=case,
                mode=mode,
                profile=profile,
                example=name,
                runs=1,
                reference=job,
                field_sha256=digest,
                matches_capture=sample if same else None,
                VV=vv["normalized"],
                HH=hh["normalized"],
                VV_worst=vv["worst"],
                HH_worst=hh["worst"],
                VV_over=vv["over_limit"],
                HH_over=hh["over_limit"],
                fields_pass=vv["pass_1e_minus_10"] and hh["pass_1e_minus_10"],
            )
    return list(seen.values())


def main(manifest, dest, partial=False):
    dest.mkdir(parents=True, exist_ok=True)
    m = load(manifest)
    rows = defaultdict(list)
    work = {}
    series = {}
    known = {}
    specs = {}
    setting_profiles = {}
    references = {}
    history = {}
    missing = []
    for job in m["jobs"]:
        name, mode, param, profile = job
        d = OUT / name
        if not (d / "done.json").exists():
            if partial:
                missing.append(name)
                continue
            raise FileNotFoundError(name)
        j = load(d / "done.json")
        assert (j["case"], j["mode"], j["profile"]) == (param, mode, profile)
        included = (
            "common",
            "worker",
            "measure",
            "watch",
            "experiment",
            "candidates",
            "geometry",
            "diagnose",
        )
        if profile.startswith(("audit-mapped-", "audit-calibration-")):
            included += ("mapped",)
        included += ("probe", "second", "trials")
        if (mode == "twice-refine" and profile == "capture") or (
            profile.startswith("audit-") and "twice-refine" in profile
        ):
            included += ("hh_metric",)
        from native_watch import enabled

        if enabled(name, profile):
            included += ("native_watch",)
        if profile == "admission":
            included += ("admission",)
            rows["admission"].extend(dict(run=name, **row) for row in load(d / "admission.json"))
        if profile == "audit-+direct":
            included += ("row_profile", "norm_check")
        if profile in ("memory", "memory-norm"):
            included += ("peak",)
        files = {k + ".py": j["hashes"].get(k + ".py") for k in included}
        fingerprint = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()[:16]
        assert history.setdefault(fingerprint, files) == files
        trace = rows["trace"] = samples(d)
        incidents_here = incidents(d, trace)
        rows["incidents"].extend(incidents_here)
        windows = plateaux(d, trace, incidents_here)
        rows["plateaux"].extend(windows)
        rows["pause_samples"].extend(pause_counters(name, j["start_timer"], trace, windows))

        if enabled(name, profile):
            from native_join import join

            information, fetched = join(d, trace, windows)
            rows["native_observer"].append(information)
            rows["native_waits"].extend(fetched)
        entries = read(d)
        if not entries:
            assert param == "pause-test" and incidents_here
            rows["telemetry"].append(
                period(
                    name,
                    "pause-test",
                    j["frequencies"][0],
                    inside(trace, j["frequencies"][0]["start"], j["frequencies"][0]["end"]),
                )
            )
            continue
        for case, _, _, meta in entries:
            opts = meta["execution_options"]
            family = "airfoil" if (case.startswith("air") or case == "curved9") else "other"
            if case in ("air9w128", "air9w192"):
                family = case
            label = f"{family}-P{opts['basis_order']}-{opts['factorization']}"
            if opts.get("dense_residual_storage") == "disk":
                label += "-disk"
            assert opts["temporary_directory"] == "" and opts["ram_budget_gib"] is None
            assert setting_profiles.setdefault(label, opts) == opts
        periods = compress(name, j, entries, rows)
        rows["frequencies"].extend(periods)
        if (d / "spec.json").exists():
            spec = load(d / "spec.json")
            assert specs.setdefault(spec["case"], spec) == spec
        series[name] = {case: x for case, ghz, x, meta in entries}
        packed = np.stack(list(series[name].values()))

        low = low_activity(trace)
        initial = j["frequencies"][0]["start"]
        last = j["frequencies"][-1]["end"]
        t0 = j["start_timer"]
        pre = inside(trace, t0, initial)
        record = dict(
            run=name,
            mode=mode,
            profile=profile,
            case=param,
            harness=fingerprint,
            start=j["start"],
            end=j["end"],
            wall_s=j["seconds"],
            before_first_s=initial - t0,
            after_last_s=t0 + j["seconds"] - last,
            between_s=sum(
                y["start"] - x["end"] for x, y in zip(j["frequencies"], j["frequencies"][1:])
            ),
            first_sample_s=trace[0]["perf_counter"] - t0,
            last_sample_s=trace[-1]["perf_counter"] - t0,
            initial_samples=len(pre),
            initial_cpu_s=delta(pre, "cpu_seconds") if pre else None,
            initial_read_bytes=delta(pre, "read_bytes") if pre else None,
            flat_s=max(
                delta(list(block)) for _, block in groupby(trace, key=lambda e: e["cpu_seconds"])
            ),
            low_s=delta(low),
            low_progress_s=delta(low, "cpu_seconds"),
            max_sample_gap_s=max(
                r["perf_counter"] - left["perf_counter"] for left, r in zip(trace, trace[1:])
            ),
            peak_MiB=j["peak_MiB"],
            cpu_s=j["cpu_seconds"],
            background_pct=j["other_cpu_percent"],
            available_min_MiB=j["min_available_MiB"],
            samples=j["samples"],
            incidents=len(incidents_here),
            stderr_bytes=(d / "stderr.txt").stat().st_size,
            fields=packed.size,
            sha256=hash_field(packed),
        )
        for k in (
            "seconds",
            "assembly_s",
            "factor_s",
            "angular_s",
            "linear_s",
            "repairs_s",
            "retry_s",
            "failed",
            "repaired",
            "retried",
        ):
            record[k] = (
                sum(p[k] or 0 for p in periods) if any(p[k] is not None for p in periods) else None
            )
        rows["runs"].append(record)
        work[name] = dict(record, periods=periods)
        if profile.startswith("audit-"):
            if (d / "mapping.json").exists():
                rows["mapped"].extend(
                    dict(run=name, case=entries[0][0], **q) for q in load(d / "mapping.json")
                )
            calibration = profile.startswith("audit-calibration-")
            variants = (
                profile.removeprefix("audit-")
                .removeprefix("disk-")
                .removeprefix("split-")
                .removeprefix("mapped-")
                .split(",")
            )
            # A repeat can be the very first (and only) item, as in audit-+direct.
            repeats = {r[1:] for r in variants if r.startswith("+")}
            if (d / "hh-metric.json").exists():
                rows["hh_metric"].extend(
                    dict(reference=name, **q) for q in load(d / "hh-metric.json")
                )
            if (d / "trial-errors.json").exists():
                for q in load(d / "trial-errors.json"):
                    rows["trial_errors"].append(dict(reference=name, **q))
            for q in load(d / "checks.json"):
                tab = (
                    "storage_control"
                    if calibration
                    else "dense_rerun"
                    if q["mode"] in repeats
                    else "dense_rows"
                )
                rows[tab].append(dict(reference=name, **q))
            case = entries[0][0]
            if case in references:
                prior = references[case]
                rows["dense_repeats"].extend(
                    compare(prior, name, series[prior][case], series[name][case], case)
                )
            else:
                references[case] = name
            if calibration:
                continue
            if repeats:
                from angle_report import angular_detail

                sep = "hh_airfoil" if case.startswith("air") else "hh_transfer"
                if profile == "audit-+direct":
                    detail = angular_detail(name, case, series)
                    distribution = load(d / "row-profile-1.json")
                    for u, v in zip(detail, distribution, strict=True):
                        assert u["angle"] == v["angle"]
                        for metric in ("equilibrated", "physical", "relative_x_L2"):
                            np.testing.assert_allclose(u[metric], v[metric], rtol=1e-12, atol=0)
                        rows["hh_controls"].append(dict(v, **u))
                    reference = series[name][case][:, 0]
                    scale = float(np.max(abs(reference)))
                    assert scale > 0
                    movement = series["capture-" + case + "-direct"][case][:, 0] - reference
                    for v in load(d / "row-profile-0.json"):
                        diff = movement[v["angle"]]
                        rows["vv_controls"].append(
                            dict(
                                v,
                                reference=name,
                                case=case,
                                mode="direct",
                                action="direct",
                                delta_real=float(diff.real),
                                delta_imag=float(diff.imag),
                                normalized=float(abs(diff) / scale),
                            )
                        )
                else:
                    rows[sep].extend(angular_detail(name, case, series))
            for variant in variants:
                if variant.startswith("+"):
                    prior_label = "capture-" + case + "-" + variant[1:]
                    rows["rerun_fields"].extend(
                        compare(
                            name, prior_label, series[name][case], series[prior_label][case], case
                        )
                    )
                    continue
                label = "capture-" + case + "-" + variant
                rows["dense_fields"].extend(
                    compare(name, label, series[name][case], series[label][case], case)
                )
        for case, x in series[name].items():
            if mode == "stock" and not profile.startswith("audit-") and case not in known:
                known[case] = name
    pairs(work, series, m["pairs"], rows)
    for name, values in series.items():
        if work[name]["profile"].startswith("audit-"):
            continue
        for case, x in values.items():
            if case not in known and partial:
                continue
            ref = known[case]
            if name != ref:
                rows["stock_fields"].extend(compare(ref, name, series[ref][case], x, case))
    rows["dense_coverage"].extend(coverage(work, series, references, specs))
    for case in ("air9w128", "air9w192"):
        if "air9" not in references or case not in references:
            continue
        assert all(
            specs[case][k] == specs["air9"][k]
            for k in ("snapshot_sha256", "source_sha256", "degree", "units", "frequency")
        )
        labels = [("dense", references["air9"], references[case])]
        for name, job in work.items():
            if job["profile"] == "capture" and case in series[name]:
                control = "capture-air9-" + job["mode"]
                if control in work:
                    labels.append((job["mode"], control, name))
        for mode, ref, trial in labels:
            rows["width_fields"].extend(
                dict(mode=mode, **row)
                for row in compare(ref, trial, series[ref]["air9"], series[trial][case], case)
            )
    write(dest / "geometry.json", specs)
    write(dest / "settings.json", setting_profiles)
    write(dest / "harness.json", history)
    write(dest / "incidents.json", rows.pop("incidents"))
    write(dest / "plateaux.json", rows.pop("plateaux"))
    if "native_waits" in rows:
        write(dest / "native-waits.json", rows.pop("native_waits"))
    write(
        dest / "warnings.json",
        dict((k, len(v)) for k, v in grouped_warnings(rows.pop("warnings", [])).items()),
    )
    rows.pop("trace", None)
    for name, items in rows.items():
        table(dest / (name + ".csv"), items)
    print(
        f"{len(series)} solver jobs. {len(missing)} pending. {len(rows['frequencies'])} frequency records."
    )


def grouped_warnings(warnings):
    groups = defaultdict(list)
    for item in warnings:
        for w in item["warnings"]:
            groups[w].append(item["run"])
    return groups


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), "--partial" in sys.argv)
