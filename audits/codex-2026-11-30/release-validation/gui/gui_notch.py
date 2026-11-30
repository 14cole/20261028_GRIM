"""Exercise load, automatic solve, export and GRIM re-import in the integrated Qt app."""
import argparse
from collections import Counter
import importlib.metadata
import json
import os
from pathlib import Path
import runpy
import shutil
import sys
import time
import traceback

parser = argparse.ArgumentParser()
parser.add_argument("repository", type=Path)
parser.add_argument("run_directory", type=Path, help="New output directory")
args = parser.parse_args()
source = args.repository.resolve()
out = args.run_directory.resolve()
out.mkdir(parents=True)
fixture = Path(__file__).resolve().with_name("notch-primitive-n0.geo")
geometry = out / fixture.name
shutil.copyfile(fixture, geometry)
output = out / "notch.grim"
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
for key in ("XDG_CONFIG_HOME", "XDG_CACHE_HOME", "MPLCONFIGDIR"):
    os.environ[key] = str(out / key.lower())
sys.path.insert(0, str(source))

import numpy as np
import psutil
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from GRIM_Backend.ui.app import GrimCutWindow

metrics = {"dialogs": [], "timings_s": {}, "package_versions": {
    name: importlib.metadata.version(name)
    for name in ("PySide6", "numpy", "scipy", "matplotlib", "psutil")
}}
clock = time.perf_counter
entry = clock()
counts = Counter()
failed = False
started = None
confirm_dialog = None
file_dialog = None

def watch_dialogs():
    global confirm_dialog, file_dialog
    w = QApplication.activeModalWidget()
    if isinstance(w, QFileDialog) and w is not file_dialog:
        file_dialog = w
        metrics["dialogs"].append(w.windowTitle())
        w.selectFile(str(geometry))
        w.accept()
    elif isinstance(w, QMessageBox) and w is not confirm_dialog:
        confirm_dialog = w
        metrics["dialogs"].append({"title": w.windowTitle(), "message": w.text()})
        w.accept()

def install_native_observer():
    # Only successful returns from the production native wrappers count as use.
    # Local PEP 669 events avoid profiling ordinary solver arithmetic.
    from ghost_backend.twod.assembly.native import near, table, far
    import inspect
    modules = {near: ("box_arguments", "box_blocks", "thin_analytic", "thin_squares",
                      "thin_remainder", "thin_contract"), table: ("evaluate",),
               far: ("far_block", "scatter_columns", "scatter_tile")}
    if not hasattr(sys, "monitoring"):
        return
    monitor = sys.monitoring
    monitor.use_tool_id(monitor.PROFILER_ID, "native-kernel witness")
    def observe(code, offset, result):
        if result is not None and result is not False:
            counts[Path(code.co_filename).stem + "." + code.co_name] += 1
    monitor.register_callback(monitor.PROFILER_ID, monitor.events.PY_RETURN, observe)
    for module, names in modules.items():
        for name in names:
            func = getattr(module, name, None)
            if inspect.isfunction(func):
                monitor.set_local_events(monitor.PROFILER_ID, func.__code__, monitor.events.PY_RETURN)

def begin(window):
    global started
    try:
        app = QApplication.instance()
        app.setQuitOnLastWindowClosed(False)
        window.main_tabs.setCurrentWidget(window.ghost_integration)
        ws = window.ghost_integration.workspace
        assert ws is not None, window.ghost_integration.load_error
        geo = ws.geometry_tab
        tab = ws.solver_tab
        ws.setCurrentWidget(geo)
        install_native_observer()
        dialog_timer = QTimer(window)
        dialog_timer.timeout.connect(watch_dialogs)
        dialog_timer.start(10)
        # The file dialog and success message are both real modal windows.
        started = clock()
        QTest.mouseClick(geo.btn_load, Qt.LeftButton)
        assert Path(geo.loaded_path).resolve() == geometry
        metrics["timings_s"]["geometry_load_including_dialogs"] = clock()-started
        ws.setCurrentWidget(tab)
        tab.cmb_units.setCurrentText("meters")
        tab.cmb_freq_mode.setCurrentIndex(0)
        tab.edit_freq_list.setText("2.5")
        tab.edit_elev_start.setText("0")
        tab.edit_elev_stop.setText("358")
        tab.edit_elev_step.setText("2")
        tab.edit_output.setText(str(output))
        tab.chk_export_after_solve.setChecked(True)
        setup = tab._capture_run_setup()
        metrics["settings"] = {key: setup[key] for key in ("accuracy", "units", "frequencies_ghz", "scattering", "execution_options")}
        metrics["mesh_workflow"] = tab.cmb_mesh_workflow.currentData()
        assert setup["angles_deg"] == list(range(0,360,2))
        assert metrics["mesh_workflow"] == "automatic" and setup["accuracy"] == "standard"
        metrics["timings_s"]["entry_to_click_load"] = started-entry
        tab.files_exported.connect(lambda paths, kind: exported(window, tab, paths))
        metrics["gui_backend_directory"] = str(Path(window.ghost_integration.backend_path).relative_to(source))
        QTest.mouseClick(tab.btn_run, Qt.LeftButton)
        assert tab.job_is_running(), tab.lbl_status.text()
    except Exception:
        error()

def error():
    global failed
    failed = True
    metrics["failure"] = traceback.format_exc()
    print(metrics["failure"], flush=True)
    QApplication.instance().exit(1)

def exported(window, tab, paths):
    try:
        metrics["timings_s"]["load_click_to_export_signal"] = clock()-started
        metrics["gui_status"] = tab.lbl_status.text()
        assert [Path(p).resolve() for p in paths] == [output]
        assert tab.last_result
        metrics["native_successful_returns"] = dict(counts)
        maps = {entry.path for entry in psutil.Process().memory_maps() if "ghost_backend" in entry.path}
        metrics["native_mappings"] = [str(Path(p).relative_to(source)) for p in sorted(maps)]
        assert any("libghost_near.so" in p for p in maps) if sys.platform.startswith("linux") else True
        if hasattr(sys, "monitoring"):
            assert counts["near.box_arguments"] and counts["near.box_blocks"]
        with np.load(output, allow_pickle=False) as z, np.load(fixture.with_name("regular-fixed-stock.npz")) as ref:
            fields = z["rcs_complex"][:,0,0,:]
            assert fields.shape == (180,2) and np.isfinite(fields).all()
            assert list(z["polarizations"]) == ["VV","HH"]
            assert json.loads(str(z["polarization_aliases_json"])) == ["TE","TM"]
            assert list(z["frequencies"]) == [2.5] and list(z["elevations"]) == [0.0]
            assert np.array_equal(z["azimuths"], ref["angles"])
            metrics["max_complex_error_over_channel_peak"] = {
                key: float(np.max(abs(fields[:,i] - ref[key])) / np.max(abs(ref[key])))
                for i,key in enumerate(("TE","TM"))
            }
            metrics["exact_match_each_channel"] = {key:bool(np.array_equal(fields[:,i], ref[key])) for i,key in enumerate(("TE","TM"))}
            assert max(metrics["max_complex_error_over_channel_peak"].values()) < 1e-10
            export_meta = json.loads(str(z["solver_metadata_json"]))["metadata"]
            metrics["quality"] = {key: export_meta.get(key) for key in ("panel_count","polynomial_degree","mesh_convergence_certified")}
            metrics["quality"]["passed"] = export_meta["quality_gate"]["passed"]
            metrics["choice"] = export_meta["execution_options"]["factorization"]
            assert metrics["quality"]["passed"] and metrics["quality"]["mesh_convergence_certified"]
        def after_import():
            try:
                if tab.job_is_running() or window._background_job_active() or window._pending_import_batches:
                    QTimer.singleShot(25, after_import)
                    return
                metrics["timings_s"]["load_click_to_grim_import"] = clock()-started
                metrics["host_status"] = window.status.currentMessage()
                metrics["host_dataset_count"] = window.table.rowCount()
                assert metrics["host_dataset_count"] == 1, metrics["host_status"]
                metrics["qt_platform"] = QApplication.platformName()
                QApplication.instance().quit()
            except Exception:
                error()
        QTimer.singleShot(50, after_import)
    except Exception:
        error()

def on_deadline():
    global failed
    failed = True
    metrics["failure"] = "GUI load/solve/export/import did not finish before timeout"
    QApplication.instance().exit(1)

# Start through the shipping application entry point. The show hook schedules
# clicks once the real main window and event loop are ready.
original_show = GrimCutWindow.show
def schedule(window):
    original_show(window)
    QTimer.singleShot(150, lambda: begin(window))
    QTimer.singleShot(75000, on_deadline)
GrimCutWindow.show = schedule
try:
    runpy.run_path(str(source / "GRIM_Backend" / "run_gui.py"), run_name="__main__")
except SystemExit as result:
    if result.code not in (0, None):
        failed = True
finally:
    if sys.platform.startswith("linux"):
        import resource
        metrics["peak_rss_mib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    (out / "gui_result.json").write_text(json.dumps(metrics, indent=2) + "\n")
print(json.dumps(metrics, indent=2))
sys.exit(int(failed))
