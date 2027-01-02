"""closed_while_tried.py CHECKOUT [RUNS=24]: GRIM is closed while the PO Solver tab tries a mesh in the background. How does it end?

GRIM's own main() runs until its last line, as its launcher starts it. The PO Solver tab opens, a rocket of 3,664 or 58,624
triangles is chosen, in every second pair of runs with **Full wave** checked, and the window is closed after 0.2 to 5 s. An exit
code other than 0 means that something breaks while Python, Qt and the libraries are taken down. Two runs go side by side.
"""
import collections
import concurrent.futures
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

INSIDE = r'''
import faulthandler, os, sys, time
faulthandler.enable()
tree, mesh, full, wait = sys.argv[1], sys.argv[2], sys.argv[3] == "full", float(sys.argv[4])
sys.path[:0] = [tree, sys.argv[5]]
os.chdir(tree)


def run():
    from PySide6 import QtCore, QtWidgets
    real = QtWidgets.QApplication.exec

    def loop(*_):
        app, later = QtWidgets.QApplication.instance(), QtCore.QTimer.singleShot
        w = next(x for x in app.topLevelWidgets() if type(x).__name__ == 'GrimCutWindow')

        def choose():
            names = [w.main_tabs.tabText(k) for k in range(w.main_tabs.count())]
            w.main_tabs.setCurrentIndex(next(k for k, name in enumerate(names) if "PO" in name))
            page = w.po_solver.workspace
            from po_method import with_boxes
            with_boxes(page)             # the "Method" list, since UPD-283
            page.mesh._choose(mesh)
            page._choose_units("inches")
            for key, text in (("frequencies_ghz", "1, 3"), ("azimuths_deg", "0, 90, 180"), ("elevations_deg", "0")):
                page.axes[key].list.setText(text)
                page.axes[key].mode.setCurrentIndex(0)
            if full:
                page.full_wave.setChecked(True)
            later(int(1000 * wait), lambda: leave(page))

        def leave(page):
            busy = bool(page._survey is not None and page._survey.running())
            print("busy" if busy else "idle", page.run_time.text()[:60], "closed", w.close(), flush=True)
            print(f"CLOSED {time.time():.3f}", flush=True)
        later(300, choose)
        return real()

    QtWidgets.QApplication.exec = staticmethod(loop)
    QtWidgets.QMessageBox.warning = staticmethod(lambda *_, **__: QtWidgets.QMessageBox.StandardButton.Discard)
    sys.argv = ['run_gui.py']
    from GRIM_Backend.ui.app import main
    return main()


if __name__ == "__main__":
    code = run()
    print('main() gave', code, flush=True)
    raise SystemExit(code)
'''


def main():
    tree, runs = Path(sys.argv[1]).resolve(), int(sys.argv[2]) if len(sys.argv) > 2 else 24
    work = Path(tempfile.mkdtemp())
    sys.path[:0] = [str(tree), str(Path(__file__).resolve().parents[2] / "checks" / "full_wave")]
    import numpy as np
    from bodies import write_stl
    from GRIM_Backend.geometry.surface import read_surface_blocks
    t = np.asarray(read_surface_blocks(str(tree / "GRIM_Backend/po/example/rocket.exo"))[0], float)
    write_stl(str(work / "small.stl"), t)
    for _ in range(2):
        middle = 0.5 * (t + np.roll(t, -1, axis=1))
        t = np.concatenate([np.stack([t[:, 0], middle[:, 0], middle[:, 2]], 1), np.stack([t[:, 1], middle[:, 1], middle[:, 0]], 1),
                            np.stack([t[:, 2], middle[:, 2], middle[:, 1]], 1), middle])
    write_stl(str(work / "large.stl"), t)
    (work / "inside.py").write_text(INSIDE)

    def one(k):
        home = work / str(k)
        home.mkdir()
        env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home), PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1')
        if os.name != 'nt':
            env.setdefault('QT_QPA_PLATFORM', 'offscreen')
        mesh, full, wait = ("small", "large")[k % 2], ("po", "full")[k // 2 % 2], 0.2 + 4.8 * (k * 0.381966 % 1.0)
        try:
            done = subprocess.run([sys.executable, '-W', 'ignore', str(work / "inside.py"), str(tree), str(work / f"{mesh}.stl"), full, str(wait),
                                   str(Path(__file__).resolve().parents[2] / "checks")],
                                  env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
            ended, code, said = time.time(), f'{done.returncode & 0xFFFFFFFF:#x}', done.stdout.decode('utf-8', 'replace')
        except subprocess.TimeoutExpired as late:
            ended, code, said = time.time(), 'hangs', (late.stdout or b'').decode('utf-8', 'replace')
        closed = [float(line.split()[1]) for line in said.splitlines() if line.startswith("CLOSED")]
        return k, mesh, full, wait, code, ended - closed[0] if closed else float('nan'), said

    print(f"Python {sys.version.split()[0]}, {sys.platform}", flush=True)
    ends = collections.Counter()
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        for k, mesh, full, wait, code, after, said in pool.map(one, range(runs)):
            busy = "busy" in said
            ends[busy, code] += 1
            print(f"run {k}: {mesh} mesh, {'Full wave' if full == 'full' else 'PO'}, closed after {wait:.1f} s, {'still trying' if busy else 'nothing running'}: "
                  f"ended {after:.1f} s later with {code}", flush=True)
            if code != '0x0':
                print("\n".join("      " + line[:200] for line in said.splitlines() if 'propagateSize' not in line)[-5000:], flush=True)
    for (busy, code), count in sorted(ends.items()):
        print(f"{'still trying' if busy else 'nothing running'}: {count} ended with {code}")


if __name__ == "__main__":
    main()
