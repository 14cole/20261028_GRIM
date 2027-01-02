"""ends_after_cancel.py CHECKOUT [RUNS=300]: does a program end well that had a full-wave run canceled just before?

UPD-275/on_pc.py once ended with code 1 on a Windows runner although all it had to say was right. Here a program of its own
each time opens GRIM's example rocket in the Full Wave tab, cancels a run, and ends a moment later, while the tab may be
trying the solver again to tell the time. Three ways in turn: "as GRIM does" (the window is closed and Python comes to its
end), "at once" as on_pc.py does (os._exit with the window still open), and "at once, no run" (the same, but nothing was
ever solved). Three programs at a time. It prints the code of each bad end, and what still went on.
"""
import faulthandler
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

WAYS = "as GRIM does", "at once", "at once, no run"


def one(tree, way, pause):
    faulthandler.enable()
    if sys.platform != "win32":
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    sys.path[:0] = [str(tree), str(tree / "tools/GHOST"), str(Path(__file__).resolve().parents[2] / "checks")]
    from PySide6.QtWidgets import QApplication
    app = QApplication([])
    from po_method import choose, new_tab
    work = Path(tempfile.mkdtemp())
    shutil.copy(tree / "GRIM_Backend/po/example/rocket.exo", work / "rocket.exo")
    tab = new_tab("full_wave")
    tab.ensure_loaded()
    tab.show()
    page = tab.workspace

    def until(done, limit=200.0):
        begun = time.perf_counter()
        while not done():
            app.processEvents()
            time.sleep(0.005)
            if time.perf_counter() - begun > limit:
                print("WRONG waited too long", flush=True)
                os._exit(7)

    def wait(seconds):
        begun = time.perf_counter()
        until(lambda: time.perf_counter() - begun > seconds)

    page.mesh._choose(str(work / "rocket.exo"))
    until(lambda: page._survey is not None and not page._reading() and not page._look.isActive() and not page._survey.running())
    page._choose_units("inches")
    for key, text in (("frequencies_ghz", "1.5"), ("azimuths_deg", "90, 120"), ("elevations_deg", "0")):
        page.axes[key].list.setText(text)
        page.axes[key].mode.setCurrentIndex(0)
    wait(0.8)
    until(lambda: not page._survey.running())
    if choose(page, "full_wave") != "full_wave":            # before UPD-284 it was a method of the one tab
        print("WRONG no full wave", flush=True)
        os._exit(8)
    wait(0.8)
    until(lambda: not page._survey.running())
    if way != "at once, no run":
        page.solve_button.click()
        wait(1.5)
        page.runs.select(page.runs.runs[-1])
        page.runs.remove_button.click()
        until(lambda: not page.job_is_running())
    page.axes["frequencies_ghz"].list.setText("2")          # so that the tab tries the solver anew
    wait(pause)
    going = [each.name for each in threading.enumerate() if each is not threading.main_thread()]
    print(f"   {way}, {pause:.2f} s after the run: tries {page._survey.running()}, threads {going}", flush=True)
    if way != "as GRIM does":
        shutil.rmtree(work, ignore_errors=True)
        os._exit(0)
    tab.close()
    wait(0.05)
    shutil.rmtree(work, ignore_errors=True)


def main():
    tree, runs = Path(sys.argv[1]).resolve(), int((sys.argv[2:] or ["300"])[0])
    ends = Counter()

    def end(number):
        way, pause = WAYS[number % 3], (0.6, 0.9, 1.2, 1.6, 2.0, 3.0)[number // 3 % 6]
        done = subprocess.run([sys.executable, "-W", "ignore", __file__, "one", str(tree), way, str(pause)],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return number, way, done.returncode, done.stdout.decode("utf-8", "replace")

    with ThreadPoolExecutor(3) as pool:
        for number, way, code, said in pool.map(end, range(runs)):
            ends[way, code] += 1
            if code or number < 3:
                print(f"{'WRONG' if code else 'ok   '} {number + 1}: ended with {code}\n{said}", flush=True)
    for way in WAYS:
        print(f"=== {way}: " + ", ".join(f"{count} ended with {code}" for (which, code), count in sorted(ends.items()) if which == way))


if __name__ == "__main__":
    one(Path(sys.argv[2]), sys.argv[3], float(sys.argv[4])) if sys.argv[1] == "one" else main()
