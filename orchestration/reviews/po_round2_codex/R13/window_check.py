"""Exercise file identity in a real GRIM window using synthetic, nonphysical fixtures."""
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import matplotlib
import numpy as np
import PySide6
from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from GRIM_Backend.assembly.model import MESH_ESTIMATE_KEY
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.tests.test_assembly_features import box, write_stl
from GRIM_Backend.ui.app import GrimCutWindow


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fixture(directory, tag, distinct):
    directory.mkdir(exist_ok=True)
    mesh, result = directory / "box.stl", directory / (directory.name + ".grim" if distinct else "sample.grim")
    write_stl(mesh, box((1, 1, tag)))
    record = dict(schema="ghost.assembly.mesh-estimate.v1", mesh=mesh.name,
                  mesh_units="meters", mesh_sha256=digest(mesh), flip_normals=False,
                  bounces=1)
    # Tags identify files. No solver or measured data is used.
    axes = np.arange(360.), np.arange(4.), np.arange(1., 51.), np.array(["VV", "HH"])
    values = np.arange(360 * 4 * 50 * 2).reshape(360, 4, 50, 2) / 1e6 + tag
    RcsGrid(*axes, values.astype(complex), rcs_domain="complex_amplitude",
            extra={MESH_ESTIMATE_KEY: json.dumps(record)}).save(result, compressed=False)
    return result


def until(ready):
    stop = time.monotonic() + 30
    while True:
        QApplication.processEvents()
        if ready():
            return
        if time.monotonic() > stop:
            raise TimeoutError("GUI did not settle")
        time.sleep(.01)


def run(folder, distinct):
    folder.mkdir()
    app = QApplication.instance() or QApplication([])
    win = GrimCutWindow(settings=QSettings(str(folder / "test.ini"), QSettings.IniFormat))
    win.show()
    app.processEvents()
    tab = win.po_solver
    win.main_tabs.setCurrentWidget(tab)
    page = tab.workspace
    report = {"environment": [platform.system(), platform.python_version(), PySide6.__version__,
                              np.__version__, matplotlib.__version__, app.platformName()]}
    paths = [fixture(folder / name, i, distinct) for i, name in enumerate("ABCDEF", 1)]
    original = [digest(p) for p in paths]
    for p in paths:
        page.open_result(str(p))
        app.processEvents()

    def key(path):
        return Path(path).parent.name

    def matches(line, ys):
        return np.allclose(line.get_ydata(), ys, rtol=0, atol=1e-9)

    def send_plot():
        win.main_tabs.setCurrentWidget(tab)
        page.plotting_button.click()
        until(lambda: not win._background_job_active() and not win._po_handover._timer.isActive())
        return [line for axes in win.plot_figure.axes for line in axes.lines
                if len(line.get_xdata()) == 360]

    runs = page.runs
    report["opened"] = [key(r.path) for r in runs.runs]
    report["checked"] = [key(r.path) for r in runs.plotted()]
    report["marked"] = key(page.result)
    report["input_mesh_folder"] = key(page.mesh.path())
    report["run_names"] = [runs.table.item(i, 1).text() for i in range(runs.table.rowCount())]
    page.plot.along.setCurrentIndex(page.plot.along.findData("azimuths"))
    page.plot.at["frequencies"][1].setCurrentIndex(2)
    page.plot.at["elevations"][1].setCurrentIndex(1)
    page.plot.polarization.setCurrentIndex(page.plot.polarization.findText("VV and HH"))
    wanted = page.plot.curves()[0]
    drawn = send_plot()
    report["drawn_count"] = len(drawn)
    report["po_legend"] = [t.get_text() for g in page.plot.figure.legends for t in g.get_texts()]
    report["plot_legend"] = [t.get_text() for ax in win.plot_figure.axes
                             if ax.get_legend() for t in ax.get_legend().get_texts()]
    report["matches"] = [key(r.path) + "-" + pol for r, pol, xs, ys in wanted
                         if any(np.array_equal(line.get_xdata(), xs) and matches(line, ys)
                                for line in drawn)]
    report["rows"] = win.table.rowCount()
    send_plot()
    report["rows_on_repeat"] = win.table.rowCount()
    if len(wanted) != 10 or len(drawn) != 10 or len(report["matches"]) != 10:
        raise ValueError("Verify the initial five-run transfer")

    dialogs = []
    accept = False

    def decide():
        box_widget = app.activeModalWidget()
        if isinstance(box_widget, QMessageBox):
            dialogs.append(box_widget.text())
            choice = QMessageBox.StandardButton.Yes if accept else QMessageBox.StandardButton.No
            if box_widget.button(choice):
                box_widget.button(choice).click()
            else:
                box_widget.reject()

    timer = QTimer()
    timer.timeout.connect(decide)
    timer.start(20)

    def send_body(index):
        win.main_tabs.setCurrentWidget(tab)
        runs.table.selectRow(index)
        if not page.assembly_button.isEnabled():
            raise RuntimeError("Assembly unavailable")
        page.assembly_button.click()
        panel = win.feature_assembly_panel
        until(lambda: not panel.job_is_running() and not panel._geometry_preview_timer.isActive())
        return panel

    panel = send_body(5)
    report["body_and_mesh"] = [key(panel.base_picker.path()), key(panel.surface_picker.path())]
    report["prior_output"] = Path(panel.output_picker.path()).relative_to(folder).as_posix()
    panel.body_turn.setText("12")
    panel.body_turn.editingFinished.emit()
    for ctrl in panel.study_fields.values():
        ctrl.setText("1")
        ctrl.editingFinished.emit()
    fields = [panel.body_turn, *panel.study_fields.values()]
    win.main_tabs.setCurrentWidget(tab)
    app.processEvents()
    report["entered"] = [f.text() for f in fields]
    send_body(5)
    report["same_again"] = [f.text() for f in fields]
    report["questions_same"] = dialogs.copy()
    send_body(4)
    report["questions_replace"] = dialogs.copy()
    report["declined_kept"] = key(panel.base_picker.path())
    report["responses_unchanged"] = original == [digest(p) for p in paths]
    # Leave the previous body selected, then accept a different file whose
    # source was replaced. This forces a change of the surface path as well.
    # Only the scratch mesh is changed. The result file stays untouched.
    altered = paths[4].with_name("box.stl")
    write_stl(altered, box((2, 2, 2)))
    dialogs.clear()
    messages = []
    panel.status_changed.connect(messages.append)
    accept = True
    send_body(4)
    report["changed_mesh"] = {
        "output": Path(panel.output_picker.path()).relative_to(folder).as_posix(),
        "picked_response": key(panel.base_picker.path()),
        "matches_original": digest(altered) == runs.current().record["mesh_sha256"],
        "accepted_path": panel.surface_picker.path() == str(altered),
        "questions": dialogs.copy(),
        "status": [s for s in messages if s and str(folder) not in s],
    }
    accept = False
    # Ordinary replacement, then a copy preserving the old byte count and timestamp.
    win.main_tabs.setCurrentWidget(tab)
    saved = paths[-1]
    fixture(saved.parent, 7, distinct)
    page.open_result(str(saved))
    drawn = send_plot()
    report["ordinary_replacement"] = {"rows": win.table.rowCount(),
                                       "name": win.table.item(win.table.rowCount()-1, 0).text()}
    for name, tag in (("ordinary", 7), ("preserved", 8)):
        if tag == 8:
            before = saved.stat()
            fixture(saved.parent, tag, distinct)
            os.utime(saved, ns=(before.st_atime_ns, before.st_mtime_ns))
            assert saved.stat().st_mtime_ns == before.st_mtime_ns and saved.stat().st_size == before.st_size
            win.main_tabs.setCurrentWidget(tab)
            page.open_result(str(saved))
            drawn = send_plot()
        ys = [ys for r, pol, xs, ys in page.plot.curves()[0] if key(r.path) == "F" and pol == "VV"][0]
        if tag == 7:
            old = ys.copy()
        report[name + "_plot"] = {
            "po_changed_since_tag7": not np.array_equal(ys, old),
            "tag7_still_visible": any(matches(line, old) for line in drawn),
            "rows": win.table.rowCount(),
            "new_data_visible": any(matches(line, ys) for line in drawn),
            "tag": tag,
        }
    timer.stop()
    win.close()
    app.processEvents()
    return report


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        os.environ["XDG_CONFIG_HOME"] = directory
        os.environ["XDG_DATA_HOME"] = directory
        application = QApplication.instance() or QApplication([])
        results = {key: run(Path(directory) / key, key == "distinct") for key in ["same", "distinct"]}
        print(json.dumps(results, indent=2))
