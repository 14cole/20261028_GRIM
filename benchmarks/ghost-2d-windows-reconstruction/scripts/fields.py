"""Read all raw GRIM archives directly. No regridding, interpolation, rounding or normalization of fields."""

import hashlib
import json
from pathlib import Path

import numpy as np
from common import GEO, REVS, load, sha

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


def table(p, rows):
    import csv

    keys = list(dict.fromkeys(k for row in rows for k in row))

    def pack(x):
        if isinstance(x, float):
            return format(x, ".12g")
        if isinstance(x, (list, dict)):
            return json.dumps(x, separators=(",", ":"))
        return x

    if not rows:
        return
    with p.open("w", newline="", encoding="utf-8") as fp:
        w = csv.DictWriter(fp, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: pack(v) for k, v in r.items()})


def hash_field(x):
    return hashlib.sha256(x.tobytes()).hexdigest()


def read(out):
    native = load(out / "native.json")
    info = load(out / "done.json")
    require(info, revision=REVS["B"], exit=0)
    require(
        native,
        extended_cluster_limit=1024,
        projection=info["profile"] == "projection",
        sheet_pairing="separate",
        experiment="standard",
        geometry_sha256=GEO,
        sha256="dff10d91843515c931428fb31a358cadf1d99eea41210cb98fde0b29e2f8a241",
    )
    assert all(x["num_threads"] == 4 for x in native["blas"] if x["user_api"] == "blas")
    assert info["pid"] == native["pid"] and info["peak_bytes"] == info["post_peak_bytes"]
    assert info["peak_bytes"] >= load(out / "atexit.json")["mem"]["peak_wset"]
    if info["case"] == "pause-test":
        return []
    if info["case"].startswith("geometry-"):
        spec = load(out / "spec.json")
        meta = load(out / "meta.json")
        settings = load(out / "options.json")
        assert meta["execution_options"] == settings
        dense = info["profile"].startswith("audit-")
        require(
            settings,
            assembly_threads=4,
            blas_threads=4,
            angle_batch_size={"air9w128": 128, "air9w192": 192}.get(spec["case"], 256),
            factorization="dense" if dense else "compressed",
            basis_order=spec["degree"],
            rhs_compression="off" if dense else "auto",
            dense_residual_storage="disk"
            if info["profile"].startswith(
                ("audit-disk-", "audit-split-", "audit-mapped-", "audit-calibration-")
            )
            else "auto",
            temporary_directory="",
            ram_budget_gib=None,
            compressed_far_method="full",
        )
        require(meta["execution_threads"], assembly=4, blas=4)
        assert len(meta["compressed_factors"]) == (0 if dense else 2)
        assert not any(meta["mirror_factors"].values())
        if dense:
            assert meta["dense_cpu_solve_count"] > 0 and meta["dense_gpu_solve_count"] == 0
        result = np.load(out / "field.npy", allow_pickle=False)
        assert (
            result.shape == (361, 2) and result.dtype == np.complex128 and np.isfinite(result).all()
        )
        return [(spec["case"], spec["frequency"], result, meta)]
    fs = [int(i) for i in info["case"].split(",")]
    assert [x["ghz"] for x in info["frequencies"]] == fs
    (dest,) = (out / "fields").iterdir()
    require(
        load(dest / "requested_settings.json"),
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
    results = []
    for i, (f, path) in enumerate(zip(fs, paths, strict=True)):
        assert path.name == f"airfoil_{i + 1:04d}_{f}GHz.grim"
        field, m = read_grim(path, f, Path(native["geometry"]))
        assert sha(Path(native["geometry"])) == GEO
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
            rhs_compression="auto",
        )
        require(m["execution_threads"], assembly=4, blas=4)
        require(
            m["exploratory_mesh"],
            requested="global",
            panels_per_wavelength=20,
            certification_performed=False,
        )
        assert not any(m["mirror_factors"].values()) and len(m["compressed_factors"]) == 2
        for factor in m["compressed_factors"]:
            op = factor["compressed"]
            require(
                op,
                operator="hmatrix",
                experiment="standard",
                projection_check=info["profile"] == "projection",
                extended_cluster_limit=1024,
                block_integrity="crc32_worker_assembly_factorization_release",
                layout_integrity="crc32_indices_ordered_block_identity",
                far_factor_integrity="crc32_before_factorization",
                operator_error_limit=1e-11,
                tolerance=1e-12,
            )
            assert op["sampled_row_error"] <= op["operator_error_limit"]
            assert factor["exact_sample_row_limit"] == 1e-12
            assert factor["max_sampled_backward_error"] <= factor["exact_sample_row_limit"]
        assert m["quality_gate"]["passed"]
        results.append(("air" + str(f), f, field, m))
    return results


def compare(ref, name, x, y, case):
    assert x.shape == y.shape == (361, 2) and np.isfinite(x).all() and np.isfinite(y).all()
    for i, pol in enumerate(POL):
        a, b = x[:, i], y[:, i]
        delta = abs(b - a)
        peak = float(max(abs(a)))
        assert peak > 0.0
        error = float(delta.max() / peak)
        yield dict(
            case=case,
            reference=ref,
            run=name,
            pol=pol,
            values=361,
            different=int(np.count_nonzero(a != b)),
            absolute=float(delta.max()),
            reference_peak=peak,
            normalized=error,
            pass_1e_minus_10=error <= 1e-10,
            over_limit=int(np.count_nonzero(delta / peak > 1e-10)),
            over_angles=np.flatnonzero(delta / peak > 1e-10).tolist(),
            worst_delta_real=float((b - a)[delta.argmax()].real),
            worst_delta_imag=float((b - a)[delta.argmax()].imag),
            relative_l2=float(np.linalg.norm(b - a) / np.linalg.norm(a)),
            worst=int(delta.argmax()),
            peak_real=float(max(abs((b - a).real))),
            peak_imag=float(max(abs((b - a).imag))),
        )
