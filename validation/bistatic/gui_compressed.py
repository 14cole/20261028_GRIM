"""Exercise the bistatic GUI, disk exports and recovery for Dense and Compressed."""
import argparse
import json
import os
from pathlib import Path
import platform
import sys
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("MPLBACKEND", "Agg")
import numpy as np
import psutil
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

FREQUENCIES = [0.91, 1.08]
INCIDENT = [43, -26, 7]
RECEIVERS = [124, -31, 93, -82, 0, 48, 163]
POLS = ["VV", "HH"]
FIELD_LIMIT = 1e-8
FIXTURE = """Title: Asymmetric dielectric prism, GUI verification

Segment: outer 3
properties: 3 0 0 1 0
-0.054 -0.034 -0.069 0.026
-0.069 0.026 -0.018 0.058
-0.018 0.058 0.061 0.03
0.061 0.03 0.071 -0.015
0.071 -0.015 0.016 -0.047
0.016 -0.047 -0.054 -0.034

IBCS_Resistances:

Dielectrics:
1 2.7 -0.09 1.05 -0.02
"""


def choose(combo, value):
    index = combo.findData(value)
    assert index >= 0, (value, [combo.itemData(i) for i in range(combo.count())])
    combo.setCurrentIndex(index)


def run_button(tab, errors):
    loop = QEventLoop()
    timeout = QTimer(singleShot=True)
    timeout.timeout.connect(loop.quit)
    tab.last_result = None
    tab.btn_run.click()
    assert tab._solve_thread is not None, (errors.call_args, tab.lbl_status.text())
    tab._solve_thread.finished.connect(loop.quit)
    timeout.start(180000)
    loop.exec()
    assert timeout.isActive(), tab.lbl_status.text()
    timeout.stop()
    assert tab.last_result, (errors.call_args, tab.lbl_status.text())
    errors.assert_not_called()


def result_grid(result):
    grid = np.empty((len(INCIDENT), len(RECEIVERS), len(FREQUENCIES), len(POLS)), complex)
    for pi, pol in enumerate(POLS):
        samples = result["co_solved_samples"][pol]
        assert len(samples) == len(INCIDENT) * len(FREQUENCIES) * len(RECEIVERS)
        seen = set()
        for row in samples:
            key = (INCIDENT.index(row["theta_inc_deg"]), sorted(RECEIVERS).index(row["theta_scat_deg"]),
                   FREQUENCIES.index(row["frequency_ghz"]))
            assert key not in seen, key
            seen.add(key)
            grid[key + (pi,)] = complex(row["rcs_amp_real"], row["rcs_amp_imag"])
    assert np.isfinite(grid).all()
    return grid


def relative(actual, reference):
    return {pol: float(np.max(np.abs(actual[..., pi] - reference[..., pi])) /
                       np.max(np.abs(reference[..., pi]))) for pi, pol in enumerate(POLS)}


def real_run(tab, output, name, mode, degree, certified):
    from ghost_backend.execution.recovery import RecoveryRun
    from ghost_backend.io.grim import load_grim_npz

    tab.edit_output.setText(str(output / (name + ".grim")))
    with patch.object(QMessageBox, "critical") as errors, patch.object(QMessageBox, "warning"), \
            patch.object(QMessageBox, "information"):
        run_button(tab, errors)
    result = tab.last_result
    md = result["metadata"]
    assert md["mesh_convergence_certified"] == certified
    assert md["quality_gate"]["passed"] and md["polynomial_degree"] == degree
    assert md["execution_options"]["factorization"] == mode
    actual = result_grid(result)
    run = result["_recovery_run"]
    recovery = RecoveryRun.open(Path(getattr(run, "directory", run)))
    assert len(recovery.completed()) == len(FREQUENCIES)
    assert recovery.arguments({})["observation_angles_deg"] == RECEIVERS
    reported = set()

    def collect(x):
        if isinstance(x, dict):
            if isinstance(x.get("linear_backend"), str):
                reported.add(x["linear_backend"])
            for v in x.values():
                collect(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                collect(v)

    collect(md)
    expected_backends = {"cpu_compressed", "cpu_hmatrix"} if mode == "compressed" else {"cpu"}
    assert reported and reported <= expected_backends, reported
    np.testing.assert_array_equal(result_grid(recovery.result()), actual)
    written = np.empty_like(actual)
    for ii, incidence in enumerate(INCIDENT):
        sign_value = str(incidence).replace("-", "m")
        with load_grim_npz(str(output / f"{name}_inc_{sign_value}.grim")) as data:
            exported = json.loads(str(data["solver_metadata_json"]))["metadata"]
            assert exported["execution_options"]["factorization"] == mode
            assert exported["mesh_convergence_certified"] == certified and exported["polynomial_degree"] == degree
            assert exported["quality_gate"]["passed"]
            assert list(data["azimuths"]) == sorted(RECEIVERS)
            assert list(data["frequencies"]) == FREQUENCIES
            assert list(data["polarizations"]) == POLS
            written[ii] = (data["rcs_amp_real"] + 1j * data["rcs_amp_imag"])[:, 0, :, :]
    np.testing.assert_array_equal(written, actual)
    # Drive the real Recover completed run action using the same manifest a user would choose.
    with patch.object(QFileDialog, "getOpenFileName", return_value=(str(recovery.directory / "run.json"), "")), \
            patch.object(QMessageBox, "critical") as errors, patch.object(QMessageBox, "warning") as warnings:
        tab._recover_completed_run()
        errors.assert_not_called()
        warnings.assert_not_called()
        assert len(tab.canvas.ax.lines) == len(FREQUENCIES) * len(INCIDENT) * len(POLS)
    info = dict(backend=mode, degree=degree, certified=certified, physical_backends=sorted(reported),
                frequency_order=FREQUENCIES, receiver_order_requested=RECEIVERS,
                receiver_axis_saved=sorted(RECEIVERS), incidences=INCIDENT, shape=list(actual.shape))
    print(name, info, flush=True)
    return written, info


def main(candidate, output):
    sys.path[:0] = [str(candidate), str(candidate / "tools/GHOST")]
    from ghost_backend.ui.solver import SolverTab

    output.mkdir(parents=True, exist_ok=True)
    fixture = output / "asymmetric.geo"
    fixture.write_text(FIXTURE, encoding="utf8")
    app = QApplication.instance() or QApplication([])
    tab = SolverTab()
    tab.resize(1280, 850)
    tab.show()
    tab.edit_geo_path.setText(str(fixture))
    choose(tab.cmb_scatter_mode, "bistatic")
    tab.btn_tools.setChecked(True)
    tab.cmb_units.setCurrentText("meters")
    for combo in (tab.cmb_elev_mode, tab.cmb_freq_mode, tab.cmb_obs_mode):
        combo.setCurrentText("List")
    for line, values in ((tab.edit_freq_list, FREQUENCIES), (tab.edit_elev_list, INCIDENT),
                         (tab.edit_obs_angles, RECEIVERS)):
        line.setText(", ".join(str(v) for v in values))
    tab.chk_export_after_solve.setChecked(True)
    assert tab.cmb_mesh_workflow.currentData() == "check" and tab._capture_run_setup()["execution_options"]["factorization"] == "dense"
    choose(tab.cmb_mesh_workflow, "single")
    bi = tab.bistatic_options_widget
    assert bi.factorization.isVisibleTo(tab) and bi.factorization.isEnabled()
    assert bi.factorization.currentData() == "dense"
    assert {bi.factorization.itemData(i) for i in range(bi.factorization.count())} == {"dense", "compressed"}
    choose(bi.density_mode, "panels_per_wavelength")
    bi.panels_per_wavelength.setValue(16)
    choose(bi.order, 2)
    records = {}
    reference, records["fixed_dense"] = real_run(tab, output, "fixed_dense", "dense", 2, False)
    choose(bi.factorization, "compressed")
    choose(tab.cmb_mesh_workflow, "check")
    assert tab._capture_run_setup()["execution_options"]["factorization"] == "dense"
    assert not bi.factorization.isVisibleTo(tab) or not bi.factorization.isEnabled()
    _, records["checked_dense"] = real_run(tab, output, "checked_dense", "dense", 1, True)
    choose(tab.cmb_mesh_workflow, "single")
    assert bi.factorization.currentData() == "compressed" and bi.order.currentData() == 2
    assert bi.panels_per_wavelength.value() == 16 and tab._capture_run_setup()["panels_per_wavelength"] == 16
    compressed, records["fixed_compressed"] = real_run(tab, output, "fixed_compressed", "compressed", 2, False)
    errors = relative(compressed, reference)
    assert max(errors.values()) < FIELD_LIMIT, errors
    assert max(relative(reference[:, ::-1], reference).values()) > 1e-3, "Receiver order control lacks contrast"
    assert fixture.read_text(encoding="utf8") == FIXTURE
    tab.close()
    app.processEvents()
    summary = dict(host=platform.platform(), visible_ram_gib=round(psutil.virtual_memory().total / 2**30, 2),
                   logical_cpus=psutil.cpu_count(), cases=records, fixed_peak_relative_error=errors,
                   criterion=FIELD_LIMIT, exported_and_recovered_fields_match_live=True,
                   distinct_complex_values_per_case=int(reference.size))
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")
    print(summary, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.candidate.resolve(), args.output.resolve())
