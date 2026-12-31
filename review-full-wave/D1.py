"""Drive GRIM's real Qt window and process worker. One isolated build per interpreter."""

import argparse
import json
import logging
import os
import threading
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import psutil
from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

here = Path(__file__).resolve().parent
stls = here / "scratch/window"
clock = time.monotonic
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)


class Monitor:
    def __init__(self):
        self.parent = psutil.Process()
        self.done = threading.Event()
        self.workers = set()
        self.peak = 0
        self.total = 0
        self.base = self.parent.memory_info().rss
        self.snap()
        self.thread = threading.Thread(target=self.poll, daemon=True)
        self.thread.start()

    def snap(self):
        rss = self.parent.memory_info().rss
        for p in self.parent.children(recursive=True):
            try:
                rss += p.memory_info().rss
                if "spawn_main" in " ".join(p.cmdline()):
                    self.workers.add(p.pid)
                    hwm = next(
                        r
                        for r in Path(f"/proc/{p.pid}/status").read_text().splitlines()
                        if r.startswith("VmHWM:")
                    )
                    self.peak = max(self.peak, int(hwm.split()[1]) * 1024)
            except (psutil.Error, OSError, StopIteration):
                pass
        self.total = max(self.total, rss)

    def poll(self):
        while not self.done.wait(0.025):
            self.snap()

    def finish(self):
        self.done.set()
        self.thread.join()
        return {
            "start_rss": self.base,
            "peak_tree_rss": self.total,
            "worker_high_water": self.peak,
        }


def exercise(label, out, tmp):
    from GRIM_Backend.po.calculation import full_wave
    from GRIM_Backend.ui.app import GrimCutWindow, install_shutdown_drain
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg

    app = QApplication(["GRIM"])
    install_shutdown_drain(app)
    w = GrimCutWindow(settings=QSettings(str(tmp / "state.ini"), QSettings.IniFormat))
    w.resize(1540, 990)
    w.show()
    w.main_tabs.setCurrentWidget(w.po_solver)
    app.processEvents()
    p = w.po_solver.workspace
    assert p and p.isVisible()
    log = {
        "build": label,
        "sha": os.environ["BUILD_SHA"],
        "threads": full_wave.threads_here(),
        "runs": [],
        "events": [],
    }

    def record():
        (out / "results.json").write_text(json.dumps(log, indent=2) + "\n")

    def screen(name):
        assert w.grab().save(str(out / (name + ".png")))

    def wait(test, why, timeout=120):
        t = clock()
        while True:
            app.processEvents()
            box = app.activeModalWidget()
            if isinstance(box, QMessageBox):
                raise RuntimeError(  # noqa: TRY004 - unexpected modal dialog
                    (box.windowTitle(), box.text(), box.informativeText())
                )
            if test():
                return
            if clock() - t > timeout:
                screen("timeout")
                raise TimeoutError(
                    (
                        why,
                        p.error.text(),
                        p.mesh_hint.text(),
                        p.run_time.text(),
                        [(r.state, r.said) for r in p.runs.runs],
                    )
                )
            time.sleep(0.012)

    def click(button):
        assert button.isEnabled() and button.isVisible(), (
            button.text(),
            p.error.text(),
        )
        QTest.mouseClick(button, Qt.LeftButton)

    def setup(body, freq, key, ready=True):
        p.mesh._choose(str(stls / (body + ".stl")))
        p.units.setCurrentIndex(p.units.findData("inches"))
        for control, text in zip(p.axes.values(), [freq, "", "0"]):
            if text:
                control.mode.setCurrentIndex(0)
                control.list.setText(text)
            else:
                control.set_range(0, 180, 1)
        if not p.full_wave.isChecked():
            p.full_wave.click()
        p.output.set_path(str(tmp / (key + ".grim")))
        if ready:
            start = clock()

            def ready_for_solve():
                return (
                    clock() - start > 0.5
                    and "GB" in p.run_time.text()
                    and p.full_wave.isChecked()
                    and not p._survey.running()
                    and p.solve_button.isEnabled()
                )

            wait(ready_for_solve, "time and memory", 150)
            print("ready", key, p.mesh_size.text(), p.run_time.text(), flush=True)
        assert p.full_wave.isChecked() and p.units.currentData() == "inches"

    def submit(key):
        before = list(p.runs.runs)
        t = clock()
        click(p.solve_button)
        wait(
            lambda: len(p.runs.runs) > len(before) or p.error.isVisible(), "add run", 10
        )
        assert len(p.runs.runs) > len(before), p.error.text()
        run = next(r for r in p.runs.runs if r not in before)
        assert run.settings["full_wave"] and run.settings["units"] == "inches"
        return run, t

    def serial(body, freq):
        start = clock()
        setup(body, freq, body)
        prediction = p.run_time.text()
        setup_s = clock() - start
        m = Monitor()
        r, t = submit(body)
        changes = []

        def step():
            x = [r.state, int(r.percent)]
            if not changes or changes[-1][1:] != x:
                changes.append([round(clock() - t, 3), *x])
            return r.state in ("Done", "Failed")

        wait(step, "solve " + body, 400)
        seconds = clock() - t
        stats = m.finish()
        print(body, seconds, stats, changes[-4:], r.said, flush=True)
        assert any(0 < v[2] < 100 for v in changes) and changes[-1][2] == 100
        assert r.state == "Done" and Path(r.path).stat().st_size > 0 and m.peak > 0
        wait(lambda: not p.job_is_running(), "completion")
        log["runs"].append(
            dict(
                body=body,
                GHz=freq,
                azimuth=[0, 180, 1],
                elevation=0,
                prediction=prediction,
                setup_s=round(setup_s, 3),
                seconds=round(seconds, 3),
                **stats,
                changes=changes,
            )
        )
        record()

    try:
        for body, freq in [
            ("sphere", "1.5"),
            ("canards", "0.7"),
            ("straight", "0.6"),
            ("rocket", "1.0"),
        ]:
            serial(body, freq)
        screen("completed")
        setup("rocket", "1.4 1.45 1.5", "cancel")
        m = Monitor()
        active, t = submit("cancel")
        wait(lambda: active.state == "Running" and m.peak > 75000000, "worker launch")
        setup("rocket", "0.55", "queued", False)
        queued, _ = submit("queued")
        assert queued.state == "Waiting" and active.state == "Running"
        log["events"].append("Running / Waiting")
        p.runs.select(active)
        wait(lambda: active.percent >= 8, "progress before cancel", 180)
        assert queued.state == "Waiting" and active.state == "Running"
        screen("waiting")
        pids = set(m.workers)
        assert pids and p.runs.current() is active
        cancel = clock()
        click(p.runs.remove_button)
        log["events"].append(active.state)
        wait(lambda: queued.state != "Waiting", "queued run starts", 40)
        delay = clock() - cancel
        log["events"].append(queued.state)
        print("queue", delay, log["events"], flush=True)
        assert queued.state == "Running" and active not in p.runs.runs
        wait(
            lambda: all(not psutil.pid_exists(pid) for pid in pids),
            "canceled worker exit",
            10,
        )
        log.update(
            cancel_at_percent=int(active.percent),
            cancel_after_s=round(cancel - t, 3),
            to_next_s=round(delay, 3),
            worker_gone_s=round(clock() - cancel, 3),
        )
        wait(lambda: not p.job_is_running(), "queued run completes", 300)
        m.finish()
        log["events"].append(queued.state)
        assert (
            queued.state == "Done"
            and Path(queued.path).exists()
            and not Path(active.path).exists()
        )
        log["canceled_file_absent"] = True
        record()
        p.runs.select(queued)
        wait(
            lambda: p.assembly_button.isEnabled() and p.plotting_button.isEnabled(),
            "buttons",
        )
        click(p.plotting_button)

        def cuts():
            return [
                line.get_label()
                for canvas in w.findChildren(FigureCanvasQTAgg)
                if canvas.isVisible()
                for ax in canvas.figure.axes
                for line in ax.lines
                if list(line.get_xdata()) == list(range(181))
            ]

        def plotted():
            return (
                w.main_tabs.currentIndex() == 0
                and w.table.rowCount() > 0
                and all(
                    any(pol in label and "0.55" in label for label in cuts())
                    for pol in ("HH", "VV")
                )
            )

        wait(plotted, "Plotting lines", 40)
        log["plot_rows"] = w.table.rowCount()
        log["cuts"] = cuts()
        screen("plot")
        w.main_tabs.setCurrentWidget(w.po_solver)
        wait(
            lambda: p.assembly_button.isVisible() and p.assembly_button.isEnabled(),
            "return to solver",
        )
        click(p.assembly_button)
        wait(lambda: w.main_tabs.currentWidget() is w.assembly_workspace, "Assembly")
        panel = w.feature_assembly_panel
        assert Path(panel.base_picker.path()) == Path(queued.path)
        assert (
            Path(panel.surface_picker.path()) == stls / "rocket.stl"
            and panel.surface_units.currentData() == "inches"
        )
        log["assembly"] = [
            Path(panel.base_picker.path()).name,
            Path(panel.surface_picker.path()).name,
            panel.surface_units.currentData(),
        ]
        wait(
            lambda: (
                not panel.job_is_running()
                and "96" in panel.surface_dimensions_label.text()
                and panel.build_button.isEnabled()
            ),
            "Assembly ready with the 96-inch mesh",
            120,
        )
        log["dimensions"] = panel.surface_dimensions_label.text()
        QTest.qWait(300)
        screen("assembly")
        record()
        print("PASS", label, log["assembly"], flush=True)
    finally:
        if p.job_is_running():
            p.request_cancel()
            wait(lambda: not p.job_is_running(), "cleanup", 45)

        # Dismiss only exit prompts from the test window with its disposable settings.
        def cleanup_dialog():
            box = app.activeModalWidget()
            if isinstance(box, QMessageBox):
                print("Test shutdown", box.windowTitle(), box.text()[:120], flush=True)
                for choice in [QMessageBox.Discard, QMessageBox.No, QMessageBox.Ok]:
                    if box.button(choice):
                        box.button(choice).click()
                        return
                box.reject()

        timer = QTimer()
        timer.timeout.connect(cleanup_dialog)
        timer.start(150)
        closed = w.close()
        timer.stop()
        assert closed, w.status.currentMessage()
        app.processEvents()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("label")
    label = parser.parse_args().label
    out = here / "data/window" / label
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="grim-d1-") as tmp:
        exercise(label, out, Path(tmp))
