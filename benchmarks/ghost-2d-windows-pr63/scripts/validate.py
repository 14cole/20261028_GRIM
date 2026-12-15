"""Read all raw GRIM archives directly. No regridding, interpolation, rounding or normalization of fields."""

import hashlib
import itertools
import json
import re
import sys
from pathlib import Path

import numpy as np
from audit_summary import table
from common import GEO, REVS, ROOT, TREES, load, sha, write

POL = ["VV", "HH"]
MiB = 2**20


def require(mapping, **expected):
    for k, v in expected.items():
        if mapping[k] != v:
            raise ValueError(f"{k} expected {v!r} found {mapping[k]!r}")


def read_grim(path, f, geo):
    with np.load(path, allow_pickle=False) as z:
        assert np.array_equal(z["azimuths"], np.arange(361))
        assert np.array_equal(z["elevations"], [0]) and np.array_equal(z["frequencies"], [f])
        assert np.array_equal(z["polarizations"], POL)
        assert Path(str(z["source_path"])).resolve() == geo
        require(
            json.loads(str(z["units"])),
            azimuth="deg",
            elevation="deg",
            frequency="GHz",
            rcs_linear_quantity="sigma_2d",
            rcs_log_unit="dBke",
        )
        assert int(z["grim_format_version"]) == 2 and bool(z["raw_complex_amplitude_preserved"])
        assert str(z["storage_domain"]) == "raw_field" and str(z["storage_kind"]) == "complex"
        assert str(z["complex_field_domain"]) == "2d_layer_potential_bare_integral_amplitude_B"
        assert str(z["amplitude_convention"]) == "A_physical_asymptotic = +j * B_stored"
        field = z["rcs_complex"]
        assert field.dtype == np.complex128 and field.shape == (361, 1, 1, 2)
        assert np.isfinite(field).all()
        envelope = json.loads(str(z["solver_metadata_json"]))
    require(
        envelope,
        polarizations=POL,
        polarization_mapping={"VV": "TE", "HH": "TM"},
        scattering_mode="monostatic",
    )
    rows = envelope["sample_diagnostics"]
    assert [
        (r["frequency_ghz"], r["theta_inc_deg"], r["theta_scat_deg"], r["polarization"])
        for r in rows
    ] == [(f, i, i, p) for i in range(361) for p in POL]
    assert np.isfinite([r["linear_residual"] for r in rows]).all()
    return field[:, 0, 0, :], envelope["metadata"]


def extract(out):
    k = out.name[0]
    full = "smoke" not in out.name
    fs = list(range(1, 11)) if full else [1]
    native = load(out / "native.json")
    info = load(out / "process.json")
    require(info, revision=REVS[k], exit=0)
    require(
        native,
        extended_cluster_limit=1024,
        projection=False,
        sheet_pairing="separate",
        experiment="standard",
        geometry_sha256=GEO,
    )
    g = TREES[k] / "tools" / "GHOST"
    geo = g / "ghost_backend" / "airfoil.geo"
    assert Path(native["geometry"]) == geo and sha(geo) == GEO
    baseline = load(ROOT / (k + "-native") / "native.json")
    assert native["sha256"] == baseline["sha256"] and native["dll"] == baseline["dll"]
    assert all(x["num_threads"] == 4 for x in native["blas"] if x["user_api"] == "blas")
    assert info["pid"] == native["pid"] and info["peak_bytes"] == info["post_peak_bytes"]
    assert info["peak_bytes"] >= load(out / "atexit.json")["mem"]["peak_wset"]
    assert [x["ghz"] for x in info["frequencies"]] == fs
    (dest,) = (out / "fields").iterdir()
    requested = load(dest / "requested_settings.json")
    require(
        requested,
        GEOMETRY_FILE="airfoil.geo",
        FREQUENCIES_GHZ=fs,
        AZIMUTHS_DEG=list(range(361)),
        GEOMETRY_UNITS="inches",
        MESH_MODE="global",
        PANELS_PER_WAVELENGTH=20,
        BASIS_ORDER=1,
        MESH_GRADING=False,
        MAX_PANELS=100000,
        FACTORIZATION="compressed",
        ANGLE_BATCH_SIZE=256,
        TEMPORARY_DIRECTORY="",
    )
    paths = sorted(dest.glob("*.grim"))
    assert len(paths) == len(fs)
    fields = []
    results = []
    logs = (out / "stdout.txt").read_text(encoding="utf-8")
    reported = re.findall(r"Completed in ([0-9.]+) s", logs)
    assert len(reported) == len(fs)
    for f, path, period, reported_s in zip(fs, paths, info["frequencies"], reported, strict=True):
        assert path.name == f"airfoil_{f:04d}_{f}GHz.grim"
        assert abs(float(reported_s) - period["seconds"]) < 0.025
        field, m = read_grim(path, f, geo)
        fields.append(field)
        require(
            m,
            strict_quality_gate=False,
            compute_condition_number=False,
            run_profile="exploratory",
            mesh_convergence_certified=False,
            linear_backend="cpu_hmatrix",
            polynomial_degree=1,
        )
        require(
            m["execution_options"],
            assembly_threads=4,
            blas_threads=4,
            angle_batch_size=256,
            factorization="compressed",
            mesh_strategy="global",
            mesh_grading=False,
            enforce_mesh_density=False,
            basis_order=1,
        )
        require(m["execution_threads"], assembly=4, blas=4)
        require(
            m["exploratory_mesh"],
            requested="global",
            panels_per_wavelength=20,
            certification_performed=False,
        )
        assert not any(m["mirror_factors"].values())
        assert len(m["compressed_factors"]) == 2
        ops = [x["compressed"] for x in m["compressed_factors"]]
        for op in ops:
            require(
                op,
                operator="hmatrix",
                experiment="standard",
                projection_check=False,
                extended_cluster_limit=1024,
                block_integrity="crc32_worker_assembly_factorization_release",
                layout_integrity="crc32_indices_ordered_block_identity",
                far_factor_integrity="crc32_before_factorization",
                operator_error_limit=1e-11,
                tolerance=1e-12,
            )
            assert op["sampled_row_error"] <= op["operator_error_limit"]
        for factor in m["compressed_factors"]:
            assert factor["exact_sample_row_limit"] == 1e-12
            assert factor["max_sampled_backward_error"] <= factor["exact_sample_row_limit"]
        threads = sorted(
            set(x["num_threads"] for event in m["linear_algebra_execution"] for x in event["pools"])
        )
        assert max(threads) == 4
        profile = m["runtime_profile"]
        stages = profile["stage_seconds"]
        row = dict(
            run=out.name,
            GHz=f,
            panels=m.get("panel_count"),
            dofs=m["dense_largest_system"],
            seconds=period["seconds"],
            assembly_s=stages["compressed_assembly"],
            factorization_s=stages["factorization"],
            solve_s=profile["wall_seconds"],
            sampled_MiB=period["sampled_MiB"],
            internal_50ms_MiB=profile["sampled_peak_process_rss_bytes"] / MiB,
            background_pct=period["other_cpu_percent"],
            quality_pass=m["quality_gate"]["passed"],
            warnings=m["warnings"],
            backend=m["linear_backend"],
            residual=m["residual_norm_max"],
            validation_seeds=[op["validation_seed"] for op in ops],
            shared_targets=[op["shared_query_targets"] for op in ops],
            sampled_row_error=max(op["sampled_row_error"] for op in ops),
            sampled_backward_error=max(
                x["max_sampled_backward_error"] for x in m["compressed_factors"]
            ),
            fallback=[op.get("hmatrix_fallback") for op in ops],
            batch_recovery=m.get("angle_batch_recovery"),
            rhs=m["sweep_compression"],
            blas_threads=threads,
            solver_threads=m["execution_threads"],
            factors=[
                {key: value for key, value in factor.items() if not isinstance(value, (list, dict))}
                for factor in m["compressed_factors"]
            ],
            calls=profile["stage_calls"],
            stages=stages,
            archive_sha256=sha(path),
        )
        results.append(row)
    arr = np.stack(fields)
    assert arr.shape == (len(fs), 361, 2)
    np.save(out / "fields.npy", arr, allow_pickle=False)
    summary = dict(
        count=arr.size,
        sha256=hashlib.sha256(arr.tobytes()).hexdigest(),
        assembly=sum(r["assembly_s"] for r in results),
        rows=results,
    )
    write(out / "summary.json", summary)
    return summary


def compare(folder, names, filename):
    series = {n: np.load(folder / n / "fields.npy", allow_pickle=False) for n in names}
    comparisons = []
    for ref, run in itertools.combinations(names, 2):
        a, b = series[ref], series[run]
        exact = np.array_equal(a, b)
        assert a.shape == b.shape and a.shape[1:] == (361, 2)
        assert np.isfinite(a).all() and np.isfinite(b).all()
        for i in range(a.shape[0]):
            for j, pol in enumerate(POL):
                x, y = a[i, :, j], b[i, :, j]
                same = np.array_equal(x, y)
                identical = x.tobytes() == y.tobytes()
                delta = np.abs(y - x)
                peak = float(np.max(np.abs(x)))
                maximum = float(np.max(delta))
                comparisons.append(
                    dict(
                        reference=ref,
                        other=run,
                        GHz=i + 1,
                        channel=pol,
                        values=len(x),
                        exact=same,
                        bitwise=identical,
                        different=np.count_nonzero(x != y),
                        absolute=maximum,
                        reference_peak=peak,
                        relative=maximum / peak if peak else "ZERO REFERENCE",
                        angle_deg=int(np.argmax(delta)) if maximum else "",
                    )
                )
        print(ref, run, "exact", exact, "bitwise", a.tobytes() == b.tobytes(), "values", a.size)
    table(folder / filename, comparisons)
    assert all(r["reference_peak"] > 0 for r in comparisons)
    return comparisons


if __name__ == "__main__":
    names = sys.argv[1:]
    for name in names:
        data = extract(ROOT / name)
        print(name, data["count"], data["sha256"], data["assembly"])
    if len(names) > 1:
        compare(ROOT, names, "smoke_checks.csv" if "smoke" in names[0] else "field_checks.csv")
