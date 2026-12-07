"""Run the application entry point and exercise its embedded workspaces."""
from pathlib import Path
import runpy
import sys
import traceback

root, result_dir = (Path(arg).resolve() for arg in sys.argv[1:])
result_dir.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(root))
sys.path.insert(0, str(root / "tools/GHOST"))

import numpy as np
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from GRIM_Backend.ui.app import GrimCutWindow
from ghost_backend.bor.kernels import _native_library
from ghost_backend.twod.assembly.native import far, near, table

outcomes = []
def check(window):
    try:
        window.main_tabs.setCurrentWidget(window.freddy_integration)
        assert window.freddy_integration.ensure_loaded()
        window.main_tabs.setCurrentWidget(window.ghost_integration)
        assert window.ghost_integration.ensure_loaded(), vars(window.ghost_integration)
        workspace = window.ghost_integration.workspace
        solver = workspace.solver_tab
        workspace.setCurrentWidget(solver)
        assert solver is not None and window.isVisible()
        calls = dict(far=far.library(), far_tile=far.tile_library(), near=near.available(),
                     table=table.library(), bor=_native_library())
        assert all(calls.values()), calls
        path = root / "airfoil.geo"
        export = result_dir / "airfoil.grim"
        errors = []
        def dialog(parent, title, message, buttons=None, *args):
            if buttons and buttons & QMessageBox.StandardButton.Discard:
                return QMessageBox.StandardButton.Discard
            errors.append((title, message))
            return QMessageBox.StandardButton.Ok
        QMessageBox.critical = QMessageBox.warning = QMessageBox.information = dialog
        solver.edit_geo_path.setText(str(path))
        solver.edit_output.setText(str(export))
        solver.chk_export_after_solve.setChecked(True)
        solver.cmb_freq_mode.setCurrentIndex(0)
        solver.edit_freq_list.setText("0.5")
        solver.cmb_elev_mode.setCurrentIndex(0)
        solver.edit_elev_list.setText("0, 45, 90, 135")
        solver.cmb_mesh_workflow.setCurrentIndex(solver.cmb_mesh_workflow.findData("single"))
        loop = QEventLoop()
        solver.btn_run.click()
        if solver._solve_thread is not None:
            solver._solve_thread.finished.connect(loop.quit)
            loop.exec()
        QApplication.instance().processEvents()
        assert not errors and solver.last_result and export.is_file(), (errors, solver.lbl_status.text())
        with np.load(export, allow_pickle=False) as saved:
            fields = saved["rcs_complex"]
            assert fields.shape == (4, 1, 1, 2) and np.isfinite(fields).all()
            assert np.any(np.abs(fields[:, 0, 0, 0]) > 0) and np.any(np.abs(fields[:, 0, 0, 1]) > 0)
            print("GUI exported TE/TM fields:", fields[:, 0, 0, :].tolist(), flush=True)
        assert solver.last_result["metadata"]["quality_gate"]["passed"]
        print("Freddy and Ghost workspaces initialized, native far/near/table/BoR loaded.", flush=True)
        outcomes.append(True)
    except BaseException:
        traceback.print_exc()
        outcomes.append(False)
    finally:
        QApplication.instance().quit()

original_show = GrimCutWindow.show
def show_window(self):
    original_show(self)
    QTimer.singleShot(0, lambda: check(self))
GrimCutWindow.show = show_window
sys.argv = [str(root / "GRIM_Backend/run_gui.py")]
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
except SystemExit as exc:
    assert exc.code == 0, exc
assert outcomes == [True], outcomes
