"""Qt regression checks for result units and selection. All sample data are synthetic."""
import json
import os
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory
import time
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import PySide6
from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from GRIM_Backend.po.calculation import mesh_estimate as writer
from GRIM_Backend.tests.test_assembly_features import box, write_stl
from GRIM_Backend.ui.app import GrimCutWindow


def wait(ready):
    deadline = time.monotonic() + 20
    while True:
        QApplication.processEvents()
        if ready():
            return
        if time.monotonic() > deadline:
            raise TimeoutError("GUI is still busy")
        time.sleep(.01)


def make(folder, name, unit, offset=0):
    """Use the actual writer with a stand-in for its computation."""
    result = folder / (name + ".grim")
    with patch.object(writer, "MeshBody") as body:
        body.return_value.most_bounces = np.array([1])
        body.return_value.left_over = np.array([0.])
        body.return_value.fields.return_value = np.ones((4, 2, 3), complex) * (offset + 1)
        writer.estimate_body_from_mesh(
            folder / "cube.stl", output_grim=result, units=unit, bounces=1,
            azimuths_deg=np.array([0, 10]) + 10 * offset,
            elevations_deg=np.array([0, 2]) + 2 * offset,
            frequencies_ghz=np.array([1, 2]) + offset)
    return result


def unit_check(folder, win):
    tab = win.po_solver
    win.main_tabs.setCurrentWidget(tab)
    page = tab.workspace
    checks = []
    timer = QTimer()
    prompts = []

    def accept():
        dlg = QApplication.activeModalWidget()
        if isinstance(dlg, QMessageBox):
            prompts.append(dlg.windowTitle())
            yes = dlg.button(QMessageBox.StandardButton.Yes)
            if yes and dlg.windowTitle() == "Replace the body?":
                yes.click()
            else:
                dlg.reject()

    timer.timeout.connect(accept)
    timer.start(30)

    def inspect(path, unit):
        win.main_tabs.setCurrentWidget(tab)
        page.open_result(str(path))
        page.runs.use_button.click()
        wait(lambda: not page._reading())
        record = page.runs.current().record
        warning = page.error.text() if not page.error.isHidden() else ""
        try:
            validated = page.settings()["units"]
        except ValueError as exc:
            validated = str(exc)
        po = page.units.currentData()
        page.assembly_button.click()
        panel = win.feature_assembly_panel
        wait(lambda: not panel.job_is_running() and not panel._geometry_preview_timer.isActive())
        if Path(panel.base_picker.path()) != path:
            raise RuntimeError("Wrong result selected")
        return dict(input=unit, stored=record.get("mesh_units"), form=po,
                    warning=warning, validated=validated, assembly=panel.surface_units.currentData())

    aliases = {"inches": ["in", "inch", "inches"], "millimeters": ["mm", "millimeters"],
               "meters": ["m", "meters", " M "], "feet": ["ft", "feet"]}
    for expected, group in aliases.items():
        for unit in group:
            path = make(folder, "unit" + str(len(checks)), unit)
            seen = inspect(path, unit)
            seen["passed"] = all(seen[k] == expected for k in ("stored", "form", "validated", "assembly"))
            checks.append(seen)
    try:
        make(folder, "unsupported", "yards")
        rejected = False
    except ValueError as exc:
        rejected = str(exc)
    with np.load(path, allow_pickle=False) as payload:
        data = {k: payload[k] for k in payload.files}
    record = json.loads(str(data[writer.RECORD_KEY]))
    record["mesh_units"] = "yards"
    data[writer.RECORD_KEY] = np.asarray(json.dumps(record))
    bad = folder / "altered.grim"
    with bad.open("wb") as out:
        np.savez(out, **data)
    altered = inspect(bad, "manually changed to yards")
    win.main_tabs.setCurrentWidget(tab)
    page.output.set_path(str(folder / "never-written.grim"))
    # Inspect the queue boundary without starting a worker.
    with patch.object(page, "_start") as intercepted:
        page.solve_button.click()
        wait(lambda: page._waiting is None)
        altered["would_start_with"] = intercepted.call_args.args[0].settings["units"] if intercepted.called else None
        page.request_cancel()
    timer.stop()
    return dict(supported=checks, unsupported_writer=rejected, altered=altered,
                questions=sorted(set(prompts)))


def cut_check(folder, win):
    tab = win.po_solver
    win.main_tabs.setCurrentWidget(tab)
    page = tab.workspace
    for i, name in enumerate("AB"):
        page.open_result(str(make(folder, name, "m", i)))
    plot = page.plot
    sent = []
    page.use_in_assembly.connect(lambda x: sent.append(Path(x["response"]).stem))
    events = []
    for sweep, change in [("azimuths", "frequencies"), ("frequencies", "elevations"),
                          ("elevations", "azimuths")]:
        plot.along.setCurrentIndex(plot.along.findData(sweep))
        for _, choice in plot.at.values():
            choice.setCurrentIndex(1)
        for marked in "AB":
            page.runs.table.selectRow("AB".index(marked))
            for pol in ("VV", "HH", "VV and HH"):
                plot.polarization.setCurrentText(pol)
                for j, expected in enumerate(("A", "AB", "B")):
                    plot.at[change][1].setCurrentIndex(j)
                    drawn = "".join(sorted({r.name for r, *_ in plot.curves()[0]}))
                    enabled = page.assembly_button.isEnabled()
                    if not enabled:
                        page.assembly_button.click()
                    correct = (marked == page.runs.current().name and drawn == expected
                               and enabled == (marked in expected) and not sent)
                    events.append([sweep, change, j, pol, marked, drawn, enabled, correct])
    page.runs.table.selectRow(1)
    page.assembly_button.click()
    panel = win.feature_assembly_panel
    wait(lambda: not panel.job_is_running() and not panel._geometry_preview_timer.isActive())
    return dict(states=len(events), passed=sum(row[-1] for row in events),
                disabled=sum(not row[-2] for row in events), handed_off=sent,
                selected=Path(panel.base_picker.path()).stem,
                columns=["sweep", "change", "index", "channel", "marked", "drawn", "enabled", "correct"],
                failures=[row for row in events if not row[-1]])


if __name__ == "__main__":
    with TemporaryDirectory() as root:
        folder = Path(root)
        os.environ["XDG_CONFIG_HOME"] = os.environ["XDG_DATA_HOME"] = root
        app = QApplication.instance() or QApplication([])
        write_stl(folder / "cube.stl", box((1, 1, 1)))
        observed = {"system": platform.system(), "python": platform.python_version(),
                    "qt": PySide6.__version__, "numpy": np.__version__, "platform": app.platformName()}
        for name, check in [("P1", unit_check), ("P6", cut_check)]:
            window = GrimCutWindow(settings=QSettings(str(folder / (name + ".ini")), QSettings.IniFormat))
            window.show()
            app.processEvents()
            observed[name] = check(folder, window)
            window.close()
            app.processEvents()
        print(json.dumps(observed, indent=2))
