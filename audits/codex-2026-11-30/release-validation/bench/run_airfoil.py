"""Time the shipped desktop worker from the first geometry read through GRIM export."""
import argparse
import hashlib
import json
import os
import platform
import sys
import tempfile
import time
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("checkout", type=Path)
parser.add_argument("frequency", type=int, choices=(5, 15))
parser.add_argument("output", type=Path)
args = parser.parse_args()
checkout = args.checkout.resolve()
source = checkout / "airfoil.geo"
frequency = args.frequency
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=False)
sys.path.insert(0, str(checkout / "tools" / "GHOST"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import numpy as np
import psutil
import scipy
from PySide6 import __version__ as qt_version
from PySide6.QtCore import QCoreApplication
from ghost_backend.execution.recovery_export import export_run
from ghost_backend.io.solver_export import export_solver_result
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.runs.setup import DEFAULT_QUALITY, geometry_dimensions, two_d_request
from ghost_backend.ui.solver import _SolveWorker

app = QCoreApplication([])
angles = list(range(-90, 90))
request = two_d_request([frequency], angles, "inches", True, "standard", "monostatic", None)
started = time.perf_counter()
snapshot, base_dir = load_geometry_snapshot(str(source), {})
read_seconds = time.perf_counter() - started
events = []
result_box, errors = [], []
with tempfile.TemporaryDirectory() as temporary:
    worker = _SolveWorker(
        snapshot=snapshot, source_path=str(source), base_dir=base_dir,
        frequencies=[frequency], elevations=angles, units="inches",
        quality_thresholds=DEFAULT_QUALITY, accuracy_target="standard",
        lu_precision=request["lu_precision"], solver_method=request["solver_method"],
        execution_options=request["execution_options"], preflight_setup=request,
        recovery_root=temporary,
    )
    worker.progress.connect(lambda pct, msg: events.append([time.perf_counter()-started, pct, msg]))
    worker.finished.connect(lambda result, path: result_box.append(result))
    worker.error.connect(errors.append)
    worker.canceled.connect(errors.append)
    worker.run()
    worker_end = time.perf_counter()
    (out / "progress.json").write_text(json.dumps(events, indent=2) + "\n")
    if len(result_box) != 1 or errors:
        raise RuntimeError(f"Desktop worker did not finish: {errors}")
    result = result_box[0]
    export_started = time.perf_counter()
    final = out / "airfoil.grim"
    export_run(result, [str(final)], lambda item, path: export_solver_result(item, path, source_path=source.name))
    ended = time.perf_counter()
    meta = worker.recovery.load(frequency)["metadata"]

with np.load(final, allow_pickle=False) as z:
    az, pols = z["azimuths"], z["polarizations"].tolist()
    field = z["rcs_complex"]
    assert np.array_equal(az, angles) and pols == ["VV", "HH"] and field.shape == (180, 1, 1, 2)
    assert np.array_equal(z["frequencies"], [frequency]) and np.isfinite(field).all()

def peak_rss():
    if sys.platform.startswith("linux"):
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    if sys.platform == "win32":
        return psutil.Process().memory_info().peak_wset / 2**20
    return None

evidence = {
    "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(), "input": str(source),
    "dimensions": geometry_dimensions(snapshot, "inches"), "segments": len(snapshot["segments"]),
    "literal_lines": sum(len(s["point_pairs"]) for s in snapshot["segments"]),
    "request": request, "app_startup_and_imports_excluded": True, "geometry_read_s": read_seconds,
    "geometry_read_to_worker_finish_s": worker_end-started, "export_s": ended-export_started,
    "geometry_read_to_export_s": ended-started, "peak_process_mib": peak_rss(),
    "final_sha256": hashlib.sha256(final.read_bytes()).hexdigest(), "field_shape": list(field.shape),
    "metadata": {k: meta.get(k) for k in ("published_mesh", "mesh_convergence_certified", "polynomial_degree",
        "panel_count_max", "dense_largest_system", "quality_gate", "runtime_profile",
        "backend_selection", "linear_backend", "execution_options", "mesh_convergence")},
    "channels": {p: {k: v.get(k) for k in ("residual_norm_max", "condition_est_max")}
                 for p, v in meta["channel_metadata"].items()},
    "versions": {"python": platform.python_version(), "platform": platform.platform(),
                 "numpy": np.__version__, "scipy": scipy.__version__, "psutil": psutil.__version__,
                 "PySide6": qt_version},
    "native_mapped": sorted({Path(m.path).name for m in psutil.Process().memory_maps()
                             if Path(m.path).name.startswith(("libghost_", "ghost_", "bor_stream_kernel"))}),
}
assert evidence["metadata"]["mesh_convergence_certified"] and evidence["metadata"]["quality_gate"]["passed"]
(out/"timing.json").write_text(json.dumps(evidence, indent=2, default=str) + "\n")
print(f"{frequency} GHz: {ended-started:.2f} s, {evidence['peak_process_mib']:.0f} MiB, "
      f"{meta['backend_selection']['selected']}, {meta['dense_largest_system']} unknowns", flush=True)
