"""Separate geometry runs and full-row audits on the same mesh. Dense LU always solves direct RHS."""

import hashlib
import json
from time import perf_counter

import numpy as np
from common import OUT, load, sha, write


def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def definition(case, method, storage="auto"):
    import scripts.benchmark_twod_asymmetric as bench
    from ghost_backend.execution.options import validate_options
    from ghost_backend.runs.exploratory import select_exploratory_mesh
    from ghost_backend.runs.inputs import load_geometry_snapshot

    is_air = case.startswith("air") or case == "curved9"
    degree = 3 if case == "sheet40" else 1
    dense = method == "dense"
    common = dict(
        assembly_threads=4,
        blas_threads=4,
        angle_batch_size={"air9w128": 128, "air9w192": 192}.get(case, 256),
        rhs_compression="off" if dense else "auto",
        dense_residual_storage=storage,
    )
    if is_air:
        freq = 9 if case == "curved9" else int(case[3:].split("w", 1)[0])
        assert 1 <= freq <= 10
        units = "inches"
        path = "ghost_backend/airfoil.geo"
        if case == "curved9":
            original, base, _, _ = bench.geometry("foil2")
        else:
            original, base = load_geometry_snapshot(str(bench.ROOT / path), {})
        snapshot, options, _ = select_exploratory_mesh(
            original,
            freq,
            mesh_mode="global",
            geometry_units=units,
            material_base_dir=base,
            factorization=method,
            panels_per_wavelength=20,
            basis_order=1,
            mesh_grading=False,
            execution_overrides=common,
        )
    else:
        if case == "coat":
            bench.CASES[case] = (
                "ghost_backend/geometry/geometries/material_examples/type4_pec_backed_coating.geo",
                1.0,
                "meters",
            )
        path = bench.CASES[case][0]
        snapshot, base, freq, units = bench.geometry(case)
        if case == "coat":
            for segment in snapshot["segments"]:
                segment["properties"][1] = "120"
        options = validate_options(
            dict(common, basis_order=degree, mesh_strategy="global", factorization=method)
        )
    spec = dict(
        case=case,
        frequency=freq,
        units=units,
        degree=degree,
        source=path,
        source_sha256=sha(bench.ROOT / path) if path else None,
        snapshot_sha256=digest({k: v for k, v in snapshot.items() if k != "source_path"}),
        segment_types=[s["seg_type"] for s in snapshot["segments"]],
        n_settings=[s["properties"][1] for s in snapshot["segments"]],
        dielectrics=snapshot.get("dielectrics"),
        impedances=snapshot.get("ibcs"),
    )
    return snapshot, base, options, spec


def read(prefix, kind):
    return np.load(str(prefix) + "-" + kind + ".npy", mmap_mode="r", allow_pickle=False)


class Audit:
    """Match by incident angle even when the dense memory gate narrows its batch."""

    def __init__(self, case, refs, out, mapped=False):
        self.mapped = mapped
        self.repeats = {r[1:] for r in refs if r.startswith("+")}
        self.detail = []
        refs = [r.removeprefix("+") for r in refs]
        assert len(refs) == len(set(refs))
        self.refs = refs
        self.case = case
        self.out = out
        self.inputs = {}
        self.checks = []
        self.index = 0
        for mode in refs:
            base = OUT / ("capture-" + case + "-" + mode)
            done = load(base / "done.json")
            assert (
                done["profile"] == "capture"
                and done["case"] == "geometry-" + case
                and done["mode"] == mode
            )
            assert load(base / "spec.json") == load(out / "spec.json")
            meta = load(base / "meta.json")
            assert meta["quality_gate"]["passed"]
            self.inputs[mode] = base

    def __call__(self, f, rhs, y, record):
        assert type(f).__name__ == "DenseFactor" and f.lu is not None and f.hierarchical is None
        assert f.mixed is None and f.mirror is None and f._condition_scaling is not None
        if self.mapped:
            assert f.event["residual_storage"] == "disk"
            raw = f._spooled_buffer
            assert np.shares_memory(f.lu, raw)
            while isinstance(raw.base, np.ndarray):
                raw = raw.base
            assert (
                raw.flags.owndata
                and raw.base is None
                and np._core.multiarray.get_handler_name(raw) == "ghost_reference_file"
            )
        pol = self.index // 361
        assert record["start"] == self.index % 361 and pol < 2
        cols = rhs.shape[1]
        assert record["angles"] == list(range(record["start"], record["start"] + cols))
        for mode, base in self.inputs.items():
            b = read(base / f"channel-{pol}", "b")
            x = read(base / f"channel-{pol}", "x")
            sl = slice(record["start"], record["start"] + cols)
            np.testing.assert_allclose(b[:, sl], rhs, rtol=1e-13, atol=0)
            xx = x[:, sl]
            assert xx.shape == y.shape and np.isfinite(xx).all()
            f.checkpoint()
            residual = rhs - f.a @ xx
            phys, equil = f.backward_errors_by_column(xx, rhs, residual)
            assert np.isfinite(phys).all() and np.isfinite(equil).all()
            self.checks.append(
                dict(
                    case=self.case,
                    mode=mode,
                    pol=["VV", "HH"][pol],
                    n=rhs.shape[0],
                    start=sl.start,
                    columns=cols,
                    physical=float(phys.max()),
                    equilibrated=float(equil.max()),
                    worst_physical=sl.start + int(phys.argmax()),
                    worst_equilibrated=sl.start + int(equil.argmax()),
                    failed=int(np.count_nonzero(np.maximum(phys, equil) > 1e-12)),
                    failed_angles=(
                        sl.start + np.flatnonzero(np.maximum(phys, equil) > 1e-12)
                    ).tolist(),
                    physical_failures=int(np.count_nonzero(phys > 1e-12)),
                    equilibrated_failures=int(np.count_nonzero(equil > 1e-12)),
                    relative_l2=float(np.linalg.norm(xx - y) / np.linalg.norm(y)),
                    rhs_max_abs=float(np.max(abs(b[:, sl] - rhs))),
                    storage=f.event.get("residual_storage", "memory"),
                )
            )
            if mode == "direct":
                # Difference of residuals on one fixed x. Do not change any solution.
                assert np.array_equal(rhs, b[:, sl])
                stored = read(base / f"channel-{pol}", "r")[:, sl]
                worst = int(equil.argmax())
                for term, part in (("retained", stored), ("operator_delta", residual - stored)):
                    p, e = f.backward_errors_by_column(xx, rhs, part)
                    assert np.isfinite(p).all() and np.isfinite(e).all()
                    self.checks[-1].update(
                        {
                            term + "_physical": float(p.max()),
                            term + "_equilibrated": float(e.max()),
                            term + "_equil_at_worst": float(e[worst]),
                        }
                    )
                if self.refs == ["direct"] and self.repeats == {"direct"}:
                    from row_profile import record as record_rows

                    record_rows(
                        self.out / f"row-profile-{pol}.json",
                        f,
                        sl.start,
                        xx,
                        rhs,
                        residual,
                        stored,
                        equil,
                        y,
                    )
                del stored, part
            if mode == "twice-refine":
                from trials import audit

                audit(self.case, base, self.out, f, pol, sl, rhs, y, xx)
                if pol == 1:
                    import hh_metric

                    if self.case in hh_metric.CASES:
                        hh_metric.audit(
                            self.case, base, self.out, sl, residual, phys, equil, f.checkpoint
                        )
            if self.repeats and pol == 1:
                # Independent dense comparison without retaining per-angle coefficient vectors.
                # Use small slices for the diagnostic L2 norms, not a second batch-sized array.
                for first in range(0, cols, 8):
                    f.checkpoint()
                    sel = slice(first, min(cols, first + 8))
                    norms = np.linalg.norm(y[:, sel], axis=0)
                    assert np.all(norms > 0)
                    rel = np.linalg.norm(xx[:, sel] - y[:, sel], axis=0) / norms
                    assert np.isfinite(rel).all()
                    for j, value in enumerate(rel, first):
                        self.detail.append(
                            dict(
                                mode=mode,
                                angle=sl.start + j,
                                physical=float(phys[j]),
                                equilibrated=float(equil[j]),
                                relative_x_L2=float(value),
                            )
                        )
            del b, x, xx, residual
        self.index += cols
        write(self.out / "checks.json", self.checks)
        if self.detail:
            write(self.out / "angles.json", self.detail)


def separate(args, out, mapped=False):
    from contextlib import nullcontext

    from mapped import mapping

    records = []
    """Two public single-polarization diagnostic solves, without the optional partner matrix."""
    import math

    from ghost_backend.twod import solver

    channels = {}
    profiles = []
    estimates = []
    inputs = []
    for user, pol in solver._CO_POLARIZED_2D_CHANNELS:
        with mapping(out, records) if mapped else nullcontext():
            channel = solver.solve_monostatic_rcs_2d_single_polarization(
                **args, polarization=pol, cfie_alpha=0.0
            )
        if mapped:
            records[-1]["pol"] = user
            write(out / "mapping.json", records)
        m = channel["metadata"]
        assert m["linear_backend"] == "cpu" and m["quality_gate"]["passed"]
        profiles.append(m["runtime_profile"])
        estimates.extend(m["experimental_cpu"].get("memory_estimates", []))
        inputs.append((m["execution_options"], m["execution_threads"]))
        channels[user] = channel
    assert inputs[0] == inputs[1] and list(channels) == ["VV", "HH"]
    # Just package the two independent physical channel records in GHOST order.
    result = solver._merge_co_polarized_2d_results(channels, _take_ownership=True)
    meta = result["metadata"]
    keys = set().union(*(p["stage_seconds"] for p in profiles))
    totals = {k: math.fsum(p["stage_seconds"].get(k, 0.0) for p in profiles) for k in keys}
    meta.update(
        execution_options=inputs[0][0],
        execution_threads=inputs[0][1],
        experimental_cpu={"memory_estimates": estimates},
        runtime_profile={
            "wall_seconds": math.fsum(p["wall_seconds"] for p in profiles),
            "stage_seconds": totals,
            "sampled_peak_process_rss_bytes": max(
                p["sampled_peak_process_rss_bytes"] for p in profiles
            ),
        },
        independent_dense_channels=True,
    )
    return result


def run(out, case, obs, watch, profile):
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d

    dense = profile.startswith("audit-")
    method = "dense" if dense else "compressed"
    mapped = profile.startswith(("audit-mapped-", "audit-calibration-"))
    storage = "disk" if mapped or profile.startswith(("audit-disk-", "audit-split-")) else "auto"
    mesh, base, opts, spec = definition(case, method, storage)
    write(out / "spec.json", spec)
    write(out / "options.json", opts)
    freq = spec["frequency"]
    watch.position = obs.position = freq
    idx = 0

    def capture(f, b, x, record):
        nonlocal idx
        pol = idx // 361
        assert pol < 2 and record["start"] == idx % 361
        cols = b.shape[1]
        start = record["start"]
        assert record["angles"] == list(range(start, start + cols))
        assert b.shape == x.shape and np.isfinite(x).all() and np.isfinite(b).all()
        arrays = [("b", b), ("x", x)]
        if pol == 1 and obs.mode == "twice-refine":
            import hh_metric

            if case in hh_metric.CASES:
                hh_metric.capture(case, out, f, b, x, record)
        if obs.mode == "direct":
            # Untimed direct controls. Measure the residual on the exact operator
            # that returned this solution while it is still alive.
            from experiment import generation

            f.checkpoint()
            assert generation(f) == record["after"]
            direct_residual = b - f.a @ x
            assert np.isfinite(direct_residual).all() and generation(f) == record["after"]
            arrays.append(("r", direct_residual))
        for key, a in arrays:
            file = out / f"channel-{pol}-{key}.npy"
            if not start:
                store = np.lib.format.open_memmap(
                    file, mode="w+", dtype=np.complex128, shape=(len(x), 361)
                )
            else:
                store = np.load(file, mmap_mode="r+", allow_pickle=False)
            store[:, start : start + cols] = a
            del store
        idx += cols

    if dense:
        assert obs.mode == "stock"
        obs.capture = Audit(
            case,
            profile[6:]
            .removeprefix("disk-")
            .removeprefix("split-")
            .removeprefix("mapped-")
            .removeprefix("calibration-")
            .split(","),
            out,
            mapped,
        )
    elif profile == "capture":
        obs.capture = capture
    elif profile == "metric":
        from norm_check import Compare

        assert obs.mode == "direct"
        obs.capture = Compare(case, out)
    else:
        assert profile in ("timing", "diagnose", "projection", "admission")
    args = dict(
        geometry_snapshot=mesh,
        frequencies_ghz=[freq],
        elevations_deg=list(range(361)),
        material_base_dir=base,
        geometry_units=spec["units"],
        compute_condition_number=not (case.startswith("air") or case == "curved9"),
    )
    is_air = case.startswith("air") or case == "curved9"
    if is_air:
        args.update(strict_quality_gate=False, solver_method="auto", max_panels=100000)
    start = perf_counter()
    with execution_scope(opts, limit_blas=True), compact_samples(), linear_precision("double"):
        result = (
            separate(args, out, mapped)
            if mapped or profile.startswith("audit-split-")
            else solve_monostatic_rcs_2d(**args)
        )
    end = perf_counter()
    meta = result["metadata"]
    # Exploratory runs use a NaN sentinel for a disabled condition estimate.
    # Keep it out of the strict JSON evidence.
    private = json.loads(json.dumps(meta, default=str), parse_constant=lambda _: None)
    write(out / "meta.json", private)
    write(out / "intervals.json", [dict(ghz=freq, start=start, end=end, seconds=end - start)])
    assert meta["quality_gate"]["passed"]
    assert meta["linear_backend"] in (
        ("cpu",) if dense else ("cpu_hmatrix", "mixed", "cpu_compressed")
    )
    samples = result["samples"]
    assert [(s["theta_inc_deg"], s["polarization"]) for s in samples] == [
        (a, p) for a in range(361) for p in ("VV", "HH")
    ]
    fields = np.array(
        [complex(s["rcs_amp_real"], s["rcs_amp_imag"]) for s in samples], np.complex128
    ).reshape(361, 2)
    assert np.isfinite(fields).all()
    np.save(out / "field.npy", fields, allow_pickle=False)
    if profile == "metric":
        assert obs.capture.index == 722
    obs.finish()
    assert (not dense or obs.capture.index == 722) and (profile != "capture" or idx == 722)
