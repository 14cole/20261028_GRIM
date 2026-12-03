"""Independent, small real-spawn sweep. See README for command and scope."""
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

import numpy as np

import inject

F = [2.45, 2.15]  # Retried frequency first in the requested output.
ANGLES = list(range(0, 360, 20))
GEOMETRY = """Title: telemetry witness
Segment: p0 2
properties: 2 12 0 0 0
0 .025 .08 .022
Segment: p1 2
properties: 2 12 0 0 0
.08 .022 .07 -.015
Segment: p2 2
properties: 2 12 0 0 0
.07 -.015 -.004 -.010
Segment: p3 2
properties: 2 12 0 0 0
-.004 -.010 0 .025
IBCS_Resistances:

Dielectrics:
"""


def fields(result):
    pairs = {}
    for channel in ("VV", "HH"):
        rows = list(result["co_solved_samples"][channel])
        angles = [r["theta_inc_deg"] for r in rows]
        assert angles == ANGLES or angles == ANGLES * len(F)
        array = np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in rows])
        assert np.isfinite(array).all() and np.max(abs(array)) > 0
        pairs[channel] = array
    return pairs


def main():
    output = Path(sys.argv[1]).resolve()
    output.mkdir()
    version, fail = sys.argv[2], sys.argv[3] == "fault"
    os.environ.update(GHOST_TELEMETRY_PARENT=str(os.getpid()), GHOST_TELEMETRY_FAULT="yes" if fail else "no",
                     GHOST_TELEMETRY_PROBE_DIR=str(output))
    from ghost_backend.execution import frequency_sweep, options
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.execution.recovery import RecoveryRun
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey
    settings = options.validate_options(dict(options.EFFICIENT_DEFAULTS, factorization="dense",
                                             basis_order=1, mesh_strategy="global", mesh_grading=False))
    arguments = dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(GEOMETRY)),
                     geometry_units="meters", frequencies_ghz=F, elevations_deg=ANGLES, solver_method="auto")
    rec = RecoveryRun.create(output/"recovery", arguments, settings, "double", False)
    events = []
    def on_complete(freq, result):
        assert freq in rec.completed()
        saved = rec.load(freq)
        assert saved["metadata"]["quality_gate"]["passed"]
        delivered = result is not None
        files = list((rec.directory / "completed").glob("*_" + str(freq) + "GHz.grim"))
        assert len(files) == 1
        with np.load(files[0], allow_pickle=False) as artifact:
            assert np.array_equal(artifact["frequencies"], [freq])
        assert ("frequency_worker" in saved["metadata"]) == (not delivered)
        events.append(dict(frequency=freq, parent_retry=delivered, completed_grim=files[0].name))
    with patch.object(frequency_sweep, "_compute", inject.instrumented_compute), \
            options.cpu_allocation_scope(2), options.execution_scope(settings, limit_blas=True):
        final = run_fresh(solve_monostatic_rcs_2d_survey, arguments, settings, "double", False,
                          frequency_workers=2, recovery=rec, on_frequency_complete=on_complete)
    fx = final["metadata"]["frequency_execution"]
    assert fx["mode"] == "parallel" and fx["workers"] == fx["computed_frequencies"] == 2
    assert fx["units_lost_to_worker_failure"] == fx["units_deferred_for_scratch"] == 0
    assert sorted(e["frequency"] for e in events) == sorted(F)
    assert [e["frequency"] for e in events if e["parent_retry"]] == ([inject.TARGET] if fail else [])
    expected = [{"frequency_ghz": inject.TARGET, "error": "MemoryError", "message": inject.MESSAGE}] if fail else []
    if version == "candidate":
        assert fx["memory_deferrals"] == expected and fx["units_deferred_for_memory"] == len(expected)
    else:
        assert "memory_deferrals" not in fx and "units_deferred_for_memory" not in fx
    from ghost_backend.runs.quality import solver_report_text
    report = solver_report_text(final["metadata"])
    visible = "Frequencies deferred to the parent after worker memory errors" in report
    assert visible == (version == "candidate" and fail)
    if visible:
        assert inject.MESSAGE in report and "2.45 GHz  MemoryError" in report
    (output/"report.txt").write_text(report, encoding="utf-8")
    reopened = RecoveryRun.open(rec.directory)
    assert reopened.manifest["state"] == "completed" and reopened.completed() == F
    assert len(list((rec.directory / "completed").glob("*.grim"))) == len(F)
    from ghost_backend.execution.recovery_export import export_run, GRID_KEYS
    from ghost_backend.io.solver_export import export_solver_result
    recovered = reopened.result()
    full_fields = fields(final)
    for ch, array in fields(recovered).items():
        assert np.array_equal(array, full_fields[ch])
        assert np.array_equal(array, np.concatenate([fields(reopened.load(f))[ch] for f in F]))
    # This is the recovery-specific streamed writer that the GUI uses for a combined GRIM.
    restored_fx = recovered["metadata"].get("frequency_execution", {})
    def require_saved_diagnostic(metadata):
        saved = metadata.get("frequency_execution", {})
        text = solver_report_text(metadata)
        expected_saved = expected if version == "candidate" else []
        assert saved.get("memory_deferrals", []) == expected_saved, saved
        assert saved.get("units_deferred_for_memory", 0) == len(expected_saved)
        assert (inject.MESSAGE in text) == bool(expected_saved)
        assert ("Frequencies deferred to the parent after worker memory errors" in text) == bool(expected_saved)
        if expected_saved:
            assert "2.45 GHz  MemoryError" in text
        return text
    (output/"reopened-report.txt").write_text(require_saved_diagnostic(recovered["metadata"]), encoding="utf-8")
    combined = output/"aggregate.grim"
    assert export_run(recovered, [str(combined)], export_solver_result) == [str(combined)]
    with np.load(combined, allow_pickle=False) as archive:
        sorted_frequencies = sorted(F)
        assert np.array_equal(archive["frequencies"], sorted_frequencies)
        saved_metadata = json.loads(str(archive["solver_metadata_json"]))["metadata"]
        # Verify all exported complex/power/phase arrays against both published frequency files.
        keys = sorted(GRID_KEYS.intersection(archive.files))
        assert "rcs_complex" in keys or {"rcs_amp_real", "rcs_amp_imag"}.issubset(keys), keys
        for i, freq in enumerate(sorted_frequencies):
            filename = next((reopened.directory/"completed").glob("*_"+str(freq)+"GHz.grim"))
            with np.load(filename, allow_pickle=False) as single:
                for key in keys:
                    assert np.array_equal(archive[key][:, :, i:i+1, :], single[key], equal_nan=True), key
    (output/"export-report.txt").write_text(require_saved_diagnostic(saved_metadata), encoding="utf-8")
    assert RecoveryRun.open(rec.directory).manifest["state"] == "exported"
    workers = [json.loads(w.read_text()) for w in output.glob("worker-*.json")]
    assert sorted(w["frequency"] for w in workers) == sorted(F)
    assert all(w["entered_numerical_dispatch"] and w["pid"] != os.getpid() for w in workers)
    assert sorted(w["frequency"] for w in workers if w["injected"]) == ([inject.TARGET] if fail else [])
    run = dict(version=version, fault=fail, parent_pid=os.getpid(), workers=workers, events=events,
               frequency_execution=fx, recovery_frequencies=reopened.completed(), state=reopened.manifest["state"], visible_in_report=visible,
               has_aggregate_telemetry_after_reopen="frequency_execution" in recovered["metadata"],
               reopened_execution=restored_fx, exported_execution=saved_metadata.get("frequency_execution", {}),
               verified_export_fields=keys, verified_export_order=sorted_frequencies)
    (output/"observations.json").write_text(json.dumps(run, indent=2))
    np.savez(output/"fields.npz", **full_fields)
    print(json.dumps(run))


if __name__ == "__main__":
    main()
