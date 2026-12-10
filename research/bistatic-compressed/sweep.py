"""Exercise full complex fields, pooled recovery, and file export on an unordered grid."""
from argparse import ArgumentParser
from itertools import product
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/GHOST"))

from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.execution.options import automatic_run, cpu_allocation_scope
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.io.grim import export_result_to_grim, load_grim_npz
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey

FREQUENCIES = [1.25, 0.85, 1.05]
INCIDENT = [31., -17., 0.]
RECEIVERS = [135., -40., 31., 0., -17., 179.75, -102.]
CHANNELS = ("VV", "HH")


def fields(result):
    values = {}
    for pol in CHANNELS:
        rows = result["co_solved_samples"][pol]
        axes = [(r["frequency_ghz"], r["theta_inc_deg"], r["theta_scat_deg"]) for r in rows]
        assert axes == list(product(FREQUENCIES, INCIDENT, RECEIVERS))
        values[pol] = np.asarray([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in rows])
        assert np.isfinite(values[pol]).all() and np.max(np.abs(values[pol])) > 0
    return values


def compare(actual, reference):
    err = {p: float(np.max(np.abs(actual[p] - reference[p])) / np.max(np.abs(reference[p]))) for p in CHANNELS}
    assert max(err.values()) < 1e-8, err
    return err


def check_export(result, expected, directory):
    paths = export_result_to_grim(result, str(directory / "sweep.grim"))
    assert len(paths) == len(INCIDENT)
    for inc, path in zip(sorted(INCIDENT), paths):
        with load_grim_npz(path) as data:
            assert np.array_equal(data["azimuths"], sorted(RECEIVERS))
            assert np.array_equal(data["frequencies"], sorted(FREQUENCIES))
            z = data["rcs_amp_real"] + 1j * data["rcs_amp_imag"]
            for ir, receiver in enumerate(sorted(RECEIVERS)):
                for jf, frequency in enumerate(sorted(FREQUENCIES)):
                    index = ((FREQUENCIES.index(frequency) * len(INCIDENT) + INCIDENT.index(inc))
                             * len(RECEIVERS) + RECEIVERS.index(receiver))
                    for k, pol in enumerate(CHANNELS):
                        assert z[ir, 0, jf, k] == expected[pol][index]


def run(output, degrees):
    examples = ROOT / "tools/GHOST/ghost_backend/geometry/geometries/material_examples"
    source = examples / "type3_bulk_dielectric.geo"
    snap, material_dir = load_geometry_snapshot(str(source), {})
    for segment in snap["segments"]:
        segment["properties"][1] = "18"
    args = dict(geometry_snapshot=snap, geometry_units="meters", material_base_dir=material_dir,
                frequencies_ghz=FREQUENCIES, incidence_angles_deg=INCIDENT, observation_angles_deg=RECEIVERS)
    evidence = []
    for degree in degrees:
        for backend, workers in (("dense", 1), ("compressed", 1), ("compressed", 2)):
            options = dict(automatic_run("bistatic")["execution_options"], factorization=backend,
                           basis_order=degree, mesh_grading=False, ram_budget_gib=5.,
                           assembly_threads=1, blas_threads=1)
            with TemporaryDirectory() as temp:
                directory = Path(temp)
                recovery = None if workers == 1 else RecoveryRun.create(
                    directory, args, options, "double", False, source_path=str(source))
                callbacks = {}
                with cpu_allocation_scope(2), compact_samples():
                    result = run_fresh(solve_bistatic_rcs_2d_survey, args, options, "double", False,
                                       frequency_workers=workers, recovery=recovery,
                                       on_frequency_complete=lambda f, r: callbacks.update({f: r is None}))
                actual = fields(result)
                meta = result["metadata"]
                assert not meta["mesh_convergence_certified"] and meta["quality_gate"]["passed"]
                if backend == "dense":
                    reference = actual
                print("case", degree, backend, workers, "panels", meta.get("panel_count"), "reported", meta.get("linear_backend"), flush=True)
                err = compare(actual, reference)
                record = meta["frequency_execution"]
                assert record["mode"] == ("parallel" if workers == 2 else "sequential"), record
                backends = set()
                for row in meta.get("frequency_metadata") or [meta]:
                    detail = row.get("metadata", row)
                    assert detail["polynomial_degree"] == degree
                    for pol in CHANNELS:
                        channel = detail["channel_metadata"][pol]
                        backends.add(channel["linear_backend"])
                        assert channel["quality_gate"]["passed"]
                if backend == "compressed":
                    assert backends <= {"cpu_compressed", "cpu_hmatrix"} and backends, backends
                if workers > 1:
                    assert record["maximum_active_workers"] == 2 and all(callbacks.values())
                    assert set(callbacks) == set(FREQUENCIES)
                    assert not record["units_deferred_for_memory"] and not record["units_lost_to_worker_failure"]
                    restored = RecoveryRun.open(recovery.directory)
                    reread = restored.result()
                    saved = fields(reread)
                    for pol in CHANNELS:
                        np.testing.assert_array_equal(saved[pol], actual[pol])
                    check_export(reread, saved, directory)
                evidence.append(dict(degree=degree, requested=backend, reported=sorted(backends),
                                     workers=workers, execution=record["mode"], relative_field_errors=err,
                                     recovered_and_reopened_exports=recovery is not None))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--degrees", type=int, nargs="+", default=[1, 2, 3])
    args = parser.parse_args()
    run(args.output, args.degrees)
