"""Time a Qt file review in a fresh process per session. No solves or builds."""
from pathlib import Path
import json
import logging
import os
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter


def require(condition, error):
    if not condition:
        raise ValueError(error)


def session(folder, distinct):
    os.environ.update(XDG_CONFIG_HOME=str(folder), XDG_DATA_HOME=str(folder),
                      QT_QPA_PLATFORM="offscreen")
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "R13"))
    from window_check import (fixture, until, digest, QApplication, QSettings,
                              GrimCutWindow, matplotlib, PySide6, np)
    import psutil
    from GRIM_Backend.ui.dataset_actions import DATASET_PATH_ROLE
    from PySide6.QtCore import Qt

    paths = [fixture(folder / key, tag, distinct) for tag, key in enumerate("ABCDEF", 1)]
    for path in paths:
        # Existing result archives only. Keep the mesh survey out of this timing.
        path.with_name("box.stl").rename(path.with_name("detached.stl"))
    before = {p: digest(p) for p in paths}
    proc = psutil.Process()
    seconds = {}
    rss = {"before": proc.memory_info().rss}
    plots = []
    body = []

    def finish(name, start):
        app.processEvents()
        seconds[name] = perf_counter() - start
        rss[name] = proc.memory_info().rss

    start = perf_counter()
    app = QApplication.instance() or QApplication([])
    window = GrimCutWindow(settings=QSettings(str(folder / "session.ini"), QSettings.IniFormat))
    window.show()
    app.processEvents()
    tab = window.po_solver
    window.main_tabs.setCurrentWidget(tab)
    page = tab.workspace
    finish("open_window", start)

    start = perf_counter()
    for path in paths:
        page.open_result(str(path))
    page.plot.along.setCurrentIndex(page.plot.along.findData("azimuths"))
    page.plot.at["frequencies"][1].setCurrentIndex(2)
    page.plot.at["elevations"][1].setCurrentIndex(1)
    page.plot.polarization.setCurrentIndex(page.plot.polarization.findText("VV and HH"))
    until(lambda: not page._look.isActive())
    finish("open_six_and_select", start)
    require(page._survey is None, "Unexpected mesh survey")
    require([Path(r.path) for r in page.runs.runs] == paths, "Unexpected PO file order")

    def send(name, files):
        start = perf_counter()
        window.main_tabs.setCurrentWidget(tab)
        if name == "plot_a":
            page.runs.select(page.runs.runs[0])
            page.runs.set_plotted(page.runs.runs[0], alone=True)
            page.plot.polarization.setCurrentIndex(page.plot.polarization.findText("VV and HH"))
        page.plotting_button.click()
        until(lambda: not window._background_job_active() and not window._po_handover._timer.isActive())
        finish(name, start)
        rows = window.table.rowCount()
        require(rows == (5 if len(files) == 5 else 6), "Unexpected row count")
        lines = [(np.array(line.get_xdata()), np.array(line.get_ydata()))
                 for ax in window.plot_figure.axes for line in ax.lines if len(line.get_xdata()) == 360]
        plots.append((name, files, lines))

    send("plot_b_to_f", paths[1:])
    send("repeat_b_to_f", paths[1:])
    send("plot_a", paths[:1])
    send("repeat_a", paths[:1])
    for name in ["assembly", "repeat_assembly"]:
        start = perf_counter()
        window.main_tabs.setCurrentWidget(tab)
        page.assembly_button.click()
        panel = window.feature_assembly_panel
        until(lambda: not panel.job_is_running() and not panel._geometry_preview_timer.isActive())
        finish(name, start)
        body.append(Path(panel.base_picker.path()))

    if sys.platform.startswith("linux"):
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    else:
        peak = getattr(proc.memory_info(), "peak_wset", None)
    require(body == [paths[0]] * 2, "Wrong response selected in Assembly")
    grids = {Path(window.table.item(i, 1).data(DATASET_PATH_ROLE)):
             window.table.item(i, 0).data(Qt.UserRole) for i in range(window.table.rowCount())}
    require(set(grids) == set(paths), "A file is missing")
    expected = {}
    for tag, path in enumerate(paths, 1):
        require(digest(path) == before[path], "Original file changed")
        grid = grids[path]
        values = np.arange(360 * 4 * 50 * 2).reshape(360, 4, 50, 2) / 1e6 + tag
        np.testing.assert_array_equal(grid.native_sample_payload()["rcs_complex"], values)
        for axis, want in zip(("azimuths", "elevations", "frequencies", "polarizations"),
                              (np.arange(360), np.arange(4), np.arange(1, 51), ["VV", "HH"])):
            np.testing.assert_array_equal(getattr(grid, axis), want)
        expected[path] = 20 * np.log10(values[:, 1, 2, :].T)
    for name, files, lines in plots:
        for path in files:
            for values in expected[path]:
                match = next((i for i, (xs, ys) in enumerate(lines)
                              if np.array_equal(xs, np.arange(360)) and
                              np.allclose(ys, values, rtol=0, atol=1e-9)), None)
                require(match is not None, f"Missing curve in {name}")
                lines.pop(match)
        require(not lines, f"Extra curve in {name}")
    window.close()
    app.processEvents()
    return {"names": "distinct" if distinct else "same", "seconds": seconds,
            "total_seconds": sum(seconds.values()), "rss_bytes": rss, "peak_bytes": max([peak or 0, *rss.values()]),
            "archive_bytes": sum(p.stat().st_size for p in paths), "checks": "passed",
            "environment": [platform.system(), platform.python_version(), PySide6.__version__,
                            np.__version__, matplotlib.__version__, app.platformName()]}


def main():
    if len(sys.argv) == 2:
        with TemporaryDirectory() as folder:
            print(json.dumps(session(Path(folder), sys.argv[1] == "distinct")))
        return
    runs = []
    for key in ["same", "distinct", "distinct", "same", "same", "distinct"]:
        result = subprocess.run([sys.executable, __file__, key], capture_output=True,
                                text=True, timeout=120)
        if result.returncode:
            raise RuntimeError(result.stderr[-2500:])
        runs.append(json.loads(result.stdout))
    summary = {}
    for key in ["same", "distinct"]:
        group = [r for r in runs if r["names"] == key]
        summary[key] = {
            "median_seconds": {k: median(r["seconds"][k] for r in group)
                               for k in group[0]["seconds"]},
            "median_total_seconds": median(r["total_seconds"] for r in group),
            "total_range": [min(r["total_seconds"] for r in group),
                            max(r["total_seconds"] for r in group)],
        }
    print(json.dumps({"summary": summary, "runs": runs}, indent=2))


if __name__ == "__main__":
    main()
