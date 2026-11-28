"""One public solve in a fresh process, with the GRIM export reopened.

  [AS_LIMIT_GIB=x] GRIM_ROOT=<tree> python job.py <label> <case> <out_prefix>

AS_LIMIT_GIB sets a hard virtual-address ceiling before NumPy is imported.
"""
import os, resource, sys
if os.environ.get("AS_LIMIT_GIB"):
    cap = int(float(os.environ["AS_LIMIT_GIB"]) * 2**30); resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
import json, tempfile, time
from pathlib import Path
import numpy as np
ROOT = Path(os.environ["GRIM_ROOT"]); sys.path.insert(0, str(ROOT / "tools" / "GHOST")); sys.path.insert(0, str(ROOT))
import fixture
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
import ghost_backend.twod.solver as solver

label, case, prefix = sys.argv[1:4]
shuffled = np.random.default_rng(5).permutation(np.arange(0.0, 360.0, 1.0))
base = dict(assembly_threads=1, blas_threads=1, mesh_strategy="global", basis_order=1)
CASES = {
    # name: (geometry text, GHz, incident angles, options, observation angles or None)
    "bean_dense_memory":    (fixture.bean(1536, 2), 4.0, shuffled, dict(base, factorization="dense", dense_residual_storage="memory"), None),
    "bean_dense_disk":      (fixture.bean(1536, 2), 4.0, shuffled, dict(base, factorization="dense", dense_residual_storage="disk"), None),
    "bean_dense_tail":      (fixture.bean(768, 2), 4.0, np.arange(0.0, 257.0), dict(base, factorization="dense"), None),      # 256 + 1
    "bean_dense_batch7":    (fixture.bean(384, 2), 4.0, shuffled[:100], dict(base, factorization="dense", angle_batch_size=33), None),  # 33,33,33,1
    "bean_dense_rhs_on":    (fixture.bean(768, 2), 4.0, shuffled, dict(base, factorization="dense", rhs_compression="on"), None),
    "bean_dense_rhs_off":   (fixture.bean(768, 2), 4.0, shuffled, dict(base, factorization="dense", rhs_compression="off"), None),
    "bean_dense_p2":        (fixture.bean(384, 2), 4.0, shuffled[:180], dict(base, factorization="dense", basis_order=2), None),
    "bean_dense_p3":        (fixture.bean(256, 2), 4.0, shuffled[:180], dict(base, factorization="dense", basis_order=3), None),
    "bean_compressed_h":    (fixture.bean(1536, 2), 4.0, shuffled, dict(base, factorization="compressed"), None),
    "bean_compressed_tile": (fixture.bean(192, 2), 4.0, shuffled, dict(base, factorization="compressed"), None),
    "bean_automatic":       (fixture.bean(768, 2), 4.0, shuffled, dict(base), None),
    "bean_bistatic":        (fixture.bean(384, 2), 4.0, np.array([0.0, 47.0, 133.0, 260.0]), dict(base, factorization="dense"), np.arange(0.0, 360.0, 3.0)),
    "bean_two_frequencies": (fixture.bean(384, 2), (3.0, 4.5), shuffled[:180], dict(base, factorization="dense"), None),
    "bean_pec_dense":       (fixture.bean_pec(768, 2), 4.0, shuffled, dict(base, factorization="dense"), None),
    "bean_pec_compressed":  (fixture.bean_pec(768, 2), 4.0, shuffled, dict(base, factorization="compressed"), None),
    "coated_dense":         (fixture.coated(512, 2), 4.0, shuffled, dict(base, factorization="dense"), None),
    "coated_compressed":    (fixture.coated(512, 2), 4.0, shuffled, dict(base, factorization="compressed"), None),
}
text, ghz, angles, options, observation = CASES[case]
frequencies = list(ghz) if isinstance(ghz, tuple) else [ghz]
parsed = parse_geometry(text)
snap = build_geometry_snapshot(*parsed)
report = dict(tree=label, case=case, as_limit_gib=os.environ.get("AS_LIMIT_GIB"), angles=len(angles))
t = time.perf_counter()
try:
    with cpu_allocation_scope(1):
        if observation is None:
            result = solver.solve_monostatic_rcs_2d(snap, frequencies, [float(a) for a in angles], geometry_units="meters",
                                                    strict_quality_gate=True, execution_options=options)
        else:
            result = solver.solve_bistatic_rcs_2d(snap, frequencies, [float(a) for a in angles], [float(a) for a in observation],
                                                  geometry_units="meters", strict_quality_gate=True, execution_options=options)
    report["solve_wall_s"] = round(time.perf_counter() - t, 3)
    meta = result["metadata"]
    arrays = {}
    for channel, rows in result["co_solved_samples"].items():
        rows = list(rows)
        for key in sorted(rows[0]):
            try: arrays[f"solved_{channel}_{key}"] = np.array([float(r[key]) for r in rows])
            except (TypeError, ValueError): pass
    try:
        from ghost_backend.io.solver_export import export_solver_result
        from ghost_backend.io.grim import load_grim_npz
        with tempfile.TemporaryDirectory() as tmp:
            written = export_solver_result(result, str(Path(tmp) / "out.grim"), source_path="", history="review")
            paths = sorted(Path(tmp).glob("*.grim"))
            report["grim_files"] = len(paths)
            for i, path in enumerate(paths):
                decoded = load_grim_npz(str(path))
                for name in decoded.files:
                    try:
                        value = np.asarray(decoded[name])
                    except Exception:
                        continue
                    if value.dtype.kind in "fciu":
                        arrays[f"grim{i}_{name}"] = value
    except Exception as exc:
        report["grim_error"] = type(exc).__name__ + ": " + str(exc)[:200]
    np.savez_compressed(prefix + ".npz", **arrays)
    report.update(outcome="solved", linear_backend=meta.get("linear_backend"), panels=meta.get("panel_count"),
                  unknowns=meta.get("dense_largest_system"), residual_norm_max=meta.get("residual_norm_max"),
                  formulation=meta.get("formulation"), rhs_batches=meta.get("dense_rhs_batch_count"),
                  max_rhs_columns=meta.get("dense_max_rhs_columns"),
                  stage_seconds=(meta.get("runtime_profile") or {}).get("stage_seconds"),
                  numeric_arrays=len(arrays), numeric_values=int(sum(a.size for a in arrays.values())))
except BaseException as exc:
    report["outcome"] = type(exc).__name__ + ": " + str(exc)[:300]
report["peak_rss_mib"] = round([int(l.split()[1]) for l in open("/proc/self/status") if l.startswith("VmHWM")][0] / 1024, 2)
report["peak_vm_mib"] = round([int(l.split()[1]) for l in open("/proc/self/status") if l.startswith("VmPeak")][0] / 1024, 2)
json.dump(report, open(prefix + ".json", "w"), indent=1, default=str)
print(json.dumps({k: report.get(k) for k in ("tree", "case", "outcome", "linear_backend", "formulation", "unknowns", "rhs_batches",
                                             "max_rhs_columns", "solve_wall_s", "peak_rss_mib", "numeric_arrays", "grim_files", "grim_error")}))
