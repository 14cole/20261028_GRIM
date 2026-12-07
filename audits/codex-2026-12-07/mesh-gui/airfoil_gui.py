"""Windows desktop smoke test: default solver/grading, one real Qt run per process."""
import argparse
import hashlib
import json
import os
import platform
import shutil
import time
from pathlib import Path

import numpy as np
import psutil
from PySide6.QtCore import QEventLoop
from PySide6.QtWidgets import QApplication, QMessageBox

from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.runs.quality import solver_report_text
from ghost_backend.ui.solver import SolverTab
from ghost_backend.twod.assembly.native import far, library_path, near, table


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", type=Path)
    parser.add_argument("case", choices=["publish", "quadrature", "floor"])
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    out = args.results.resolve() / args.case
    out.mkdir(exist_ok=True, parents=True)
    source = args.candidate.resolve() / "airfoil.geo"
    geo = out / "airfoil.geo"
    shutil.copyfile(source, geo)
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    app = QApplication([])
    tab = SolverTab()
    tab.resize(1150, 740)
    tab.show()
    alerts = []

    def record_dialog(parent, title, message):
        alerts.append([title, message])
        return QMessageBox.StandardButton.Ok

    QMessageBox.critical = QMessageBox.warning = QMessageBox.information = record_dialog
    tab.edit_geo_path.setText(str(geo))
    tab.edit_output.setText(str(out / "out.grim"))
    tab.chk_export_after_solve.setChecked(True)
    tab.cmb_freq_mode.setCurrentIndex(0)
    tab.edit_freq_list.setText("18")
    tab.cmb_elev_mode.setCurrentIndex(0)
    angles = list(range(0, 360, 2))
    tab.edit_elev_list.setText(", ".join(map(str, angles)))
    tab.btn_tools.click()
    tab.cmb_mesh_workflow.setCurrentIndex(tab.cmb_mesh_workflow.findData("single"))
    controls = tab.twod_options_widget
    n = 2 if args.case == "quadrature" else 4
    controls.order.setCurrentIndex(controls.order.findData(2))
    controls.density_mode.setCurrentIndex(controls.density_mode.findData("panels_per_primitive"))
    controls.panels_per_primitive.setValue(n)
    controls.enforce_mesh_density.setChecked(args.case == "floor")
    assert controls.factorization.currentData() == "automatic"
    assert controls.grading.isChecked()
    tab.btn_tools.click()
    app.processEvents()
    setup = tab._capture_run_setup()
    assert setup["units"] == "inches" and setup["angles_deg"] == angles
    assert setup["panels_per_primitive"] == n and not setup["mesh_certification"]
    record = dict(case=args.case, geometry_hash=digest, host=platform.platform(),
                  python=platform.python_version(), cpus=os.cpu_count(), setup=setup)
    assert far.library() and far.tile_library() and table.library() and near.available()
    record["native_libraries"] = {name: library_path(name).name for name in ("far", "near", "table")}
    start = time.monotonic()
    loop = QEventLoop()
    tab.btn_run.click()
    if tab._solve_thread is not None:
        tab._solve_thread.finished.connect(loop.quit)
        loop.exec()
    app.processEvents()
    record.update(wall_seconds=time.monotonic() - start, alerts=alerts,
                  status=tab.lbl_status.text(), details=tab.lbl_result_details.text(),
                  details_visible=tab.lbl_result_details.isVisibleTo(tab), process_peak_rss=getattr(psutil.Process().memory_info(), "peak_wset", None))
    assert hashlib.sha256(geo.read_bytes()).hexdigest() == digest
    fields = {}
    result = tab.last_result
    if result:
        meta = result["metadata"]
        record.update(metadata=meta, report=solver_report_text(meta))
        for pol in ("VV", "HH"):
            rows = sorted(result["co_solved_samples"][pol], key=lambda r: r["theta_inc_deg"])
            np.testing.assert_array_equal([r["theta_inc_deg"] for r in rows], angles)
            fields[pol] = np.array([complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in rows])
            assert np.isfinite(fields[pol]).all()
        np.savez(out / "fields.npz", **fields)
        with np.load(Path(__file__).with_name("claude_graded_reference.npz")) as reference:
            record["normalized_complex_error"] = {
                p: float(np.max(np.abs(fields[p] - reference[key])) / np.max(np.abs(reference[key])))
                for p, key in (("VV", "TE"), ("HH", "TM"))
            }
        with np.load(out / "out.grim", allow_pickle=False) as stored:
            record["export_metadata"] = json.loads(str(stored["solver_metadata_json"]))["metadata"]
            record["export_history"] = str(stored["history"])
            np.testing.assert_array_equal(np.column_stack([fields["VV"], fields["HH"]]), stored["rcs_complex"][:, 0, 0, :])
        reopened = RecoveryRun.open(result["_recovery_run"]).result()
        record["reopened_report"] = solver_report_text(reopened["metadata"])
    (out / "record.json").write_text(json.dumps(record, default=str, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in record.items() if k not in {"metadata", "export_metadata", "setup", "reopened_report"}}, default=str), flush=True)
    if args.case == "publish":
        assert result and not alerts
        for obj in (record["metadata"], record["export_metadata"]):
            unit = obj["frequency_metadata"][0]["metadata"] if obj.get("frequency_metadata") else obj
            assert unit["panels_per_primitive"] == 4
            assert not unit["mesh_convergence_certified"] and unit["quality_gate"]["passed"]
            assert unit["execution_options"]["basis_order"] == 2 and not unit["execution_options"]["enforce_mesh_density"]
        assert max(record["normalized_complex_error"].values()) <= 1e-9
        assert record["details_visible"] and "|k|L" in record["details"]
        assert "uncertified" in record["details"].lower() and "|k|L" in record["report"]
    else:
        assert result is None and not (out / "out.grim").exists()
        text = " ".join(s for _title, s in alerts).lower()
        if args.case == "floor":
            assert "under-resolv" in text and "n=4" in text
        else:
            assert "quadrature" in text and "increase" in text
    tab.close()


if __name__ == "__main__":
    main()
