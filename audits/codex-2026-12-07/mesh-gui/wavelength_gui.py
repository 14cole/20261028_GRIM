"""Exercise the GUI's direct PPW control against an equivalent literal input file."""
import argparse
import hashlib
import json
import re
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QEventLoop
from PySide6.QtWidgets import QApplication, QMessageBox

from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.runs.quality import solver_report_text
from ghost_backend.ui.solver import SolverTab
from ghost_backend.twod.assembly.native import far, near, table


POLARIZATIONS = ("VV", "HH")
FREQUENCIES = [2.0, 2.1]
ANGLES = list(range(0, 360, 2))


def compare(directory):
    paths = [directory / case for case in ("manual", "literal")]
    records = [json.loads((p / "record.json").read_text()) for p in paths]
    assert records[0]["panel_counts"] == records[1]["panel_counts"]
    errors = {}
    with np.load(paths[0] / "fields.npz") as tested, np.load(paths[1] / "fields.npz") as literal:
        for frequency in FREQUENCIES:
            for polarization in POLARIZATIONS:
                key = f"{frequency}_{polarization}"
                errors[key] = float(np.max(np.abs(tested[key] - literal[key])) / np.max(np.abs(literal[key])))
    assert max(errors.values()) < 1e-9, errors
    summary = dict(panel_counts=records[0]["panel_counts"], maximum_complex_difference_over_peak=errors)
    (directory / "comparison.json").write_text(json.dumps(summary, indent=2))
    print("Equivalent geometry N=-10 and 10 panels per wavelength:", summary, flush=True)


def choose(control, value):
    index = control.findData(value)
    assert index >= 0, value
    control.setCurrentIndex(index)


def visible_under_collapsed_advanced(control, tab):
    point = control.mapTo(tab, control.rect().center())
    assert control.isVisibleTo(tab) and tab.rect().contains(point)
    hit = tab.childAt(point)
    assert hit is control or control.isAncestorOf(hit)


def run(root, directory, mode):
    source = root / "airfoil.geo"
    original = source.read_bytes()
    submitted = original
    if mode == "literal":
        submitted, replacements = re.subn(rb"(?m)^(properties:[^\S\r\n]+\d+[^\S\r\n]+)-20(?=\s)", rb"\g<1>-10", original)
        assert replacements > 0 and replacements == original.count(b"properties:")
    directory.mkdir(parents=True, exist_ok=True)
    geo = directory / "airfoil.geo"
    geo.write_bytes(submitted)
    app = QApplication([])
    tab = SolverTab()
    tab.resize(1170, 760)
    tab.show()
    app.processEvents()
    o = tab.twod_options_widget
    assert not tab.btn_tools.isChecked() and tab.cmb_mesh_workflow.currentData() == "automatic"
    visible_under_collapsed_advanced(tab.cmb_mesh_workflow, tab)
    tab.edit_geo_path.setText(str(geo))
    tab.edit_output.setText(str(directory / "combined.grim"))
    tab.chk_export_after_solve.setChecked(True)
    tab.cmb_freq_mode.setCurrentIndex(0)
    tab.edit_freq_list.setText("2, 2.1")
    tab.cmb_elev_mode.setCurrentIndex(0)
    tab.edit_elev_list.setText(", ".join(map(str, ANGLES)))
    choose(tab.cmb_mesh_workflow, "single")
    choose(o.order, 3)
    if mode == "manual":
        choose(o.density_mode, "panels_per_wavelength")
        o.panels_per_wavelength.setValue(10)
    else:
        assert o.density_mode.currentData() == "geometry"
    app.processEvents()
    for widget in (o.order, o.density_mode, tab.btn_run):
        visible_under_collapsed_advanced(widget, tab)
    if mode == "manual":
        visible_under_collapsed_advanced(o.panels_per_wavelength, tab)
    assert not tab.btn_tools.isChecked() and o.enforce_mesh_density.isChecked()
    setup = tab._capture_run_setup()
    assert setup["frequencies_ghz"] == FREQUENCIES and setup["angles_deg"] == ANGLES
    assert setup.get("panels_per_wavelength") == (10 if mode == "manual" else None)
    assert setup["execution_options"]["basis_order"] == 3 and not setup["mesh_certification"]
    assert setup["units"] == "inches" and setup["execution_options"]["enforce_mesh_density"]
    assert far.library() and far.tile_library() and table.library() and near.available()
    alerts = []
    def capture_dialog(parent, title, message):
        alerts.append([title, message])
        return QMessageBox.StandardButton.Ok
    QMessageBox.critical = QMessageBox.information = QMessageBox.warning = capture_dialog
    start = time.monotonic()
    loop = QEventLoop()
    tab.btn_run.click()
    if tab._solve_thread is not None:
        tab._solve_thread.finished.connect(loop.quit)
        loop.exec()
    app.processEvents()
    result = tab.last_result
    record = dict(mode=mode, seconds=time.monotonic()-start, status=tab.lbl_status.text(),
                  details=tab.lbl_result_details.text(), alerts=alerts,
                  source_sha256=hashlib.sha256(submitted).hexdigest(), setup=setup)
    log = directory / "record.json"
    log.write_text(json.dumps(record, indent=2))
    assert result and not alerts, record
    assert geo.read_bytes() == submitted and source.read_bytes() == original
    record["panel_counts"] = []
    fields = {}
    meta = result["metadata"]
    others = [meta, RecoveryRun.open(result["_recovery_run"]).result()["metadata"]]
    with np.load(directory / "combined.grim", allow_pickle=False) as stored:
        others.append(json.loads(str(stored["solver_metadata_json"]))["metadata"])
        record["export_history"] = str(stored["history"])
        np.testing.assert_array_equal(FREQUENCIES, stored["frequencies"])
        np.testing.assert_array_equal(ANGLES, stored["azimuths"])
        for i, freq in enumerate(FREQUENCIES):
            for j, pol in enumerate(POLARIZATIONS):
                rows = sorted((r for r in result["co_solved_samples"][pol] if float(r["frequency_ghz"]) == freq), key=lambda r: r["theta_inc_deg"])
                np.testing.assert_array_equal([r["theta_inc_deg"] for r in rows], ANGLES)
                values = np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in rows])
                assert np.isfinite(values).all()
                np.testing.assert_array_equal(values, stored["rcs_complex"][:,0,i,j])
                fields[f"{freq}_{pol}"] = values
    for metadata in others:
        assert metadata["execution_options"]["enforce_mesh_density"]
        assert metadata.get("panels_per_wavelength") == (10 if mode == "manual" else None)
        assert not metadata["mesh_convergence_certified"]
        assert int(metadata["polynomial_degree"]) == 3
        units = metadata["frequency_metadata"]
        assert len(units) == len(FREQUENCIES)
        for unit in units:
            m = unit["metadata"]
            assert m.get("panels_per_wavelength") == (10 if mode == "manual" else None)
            assert m["quality_gate"]["passed"] and not m["mesh_convergence_certified"]
            assert m["execution_options"]["basis_order"] == 3 and m["execution_options"]["enforce_mesh_density"]
    record["panel_counts"] = [int(entry["metadata"]["panel_count"]) for entry in meta["frequency_metadata"]]
    record["report"] = solver_report_text(meta)
    record["reopened_report"] = solver_report_text(others[1])
    if mode == "manual":
        for key in ("report", "reopened_report", "details", "export_history"):
            assert "per wavelength" in record[key].lower() and "uncertified" in record[key].lower(), (key, record[key])
    record["metadata"] = meta
    record["export_metadata"] = others[-1]
    log.write_text(json.dumps(record, indent=2, default=str))
    print("Published", mode, record["seconds"], record["panel_counts"], record["details"], flush=True)
    np.savez(directory / "fields.npz", **fields)
    tab.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", type=Path)
    parser.add_argument("mode", choices=["manual", "literal", "compare"])
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    if args.mode == "compare":
        compare(args.results.resolve())
    else:
        run(args.candidate.resolve(), args.results.resolve() / args.mode, args.mode)
