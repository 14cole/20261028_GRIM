"""How long the PO Solver tab reads a rocket, how long its window stands still meanwhile, and how long one picture takes at rest and while the view turns.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-093/speed.py [FINENESS,...]
"""
import faulthandler
import os
import sys
import time
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 200)), exit=True)          # says where it hangs
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE), str(HERE.parent / 'UPD-073'), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from matplotlib.backend_bases import MouseEvent
from PySide6.QtWidgets import QMessageBox
from hand import browse, pause
from rocket import rocket
from window import open_window, settle, work



def write_stl(path, mesh):
    record = np.zeros(len(mesh), dtype=[('numbers', '<f4', 12), ('rest', '<u2')])
    record['numbers'][:, 3:] = mesh.reshape(-1, 9)
    path.write_bytes(b'rocket'.ljust(80) + np.uint32(len(mesh)).tobytes() + record.tobytes())


for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
window = open_window(1550, 900); settle(window, .2)
window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .3)
page = window.po_solver.workspace; canvas = page.canvas


def mouse(kind, moved):
    x, y = 0.5 * canvas.figure.bbox.size
    canvas.callbacks.process(kind, MouseEvent(kind, canvas, x + moved, y, 1, **({'buttons': [1]} if kind.startswith('motion') else {})))


for fine in [float(k) for k in (sys.argv[1] if len(sys.argv) > 1 else '1,3,6,14').split(',')]:
    mesh = np.concatenate(list(rocket(fine).values()))
    file = work / f'rocket {fine:g}.stl'; write_stl(file, mesh)
    began = time.monotonic(); browse(page, file, wait=False)
    done, still = pause(60, lambda: page._survey is not None and page._survey.blocks is not None and 'body' in canvas.model.group_ids)
    took = time.monotonic() - began
    _, later = pause(1.5)
    page._survey.stop(); pause(10, lambda: not page._survey.running())        # the trial looks, which take the processor for a while
    times = {}
    for state in ('at rest', 'turning'):
        if state == 'turning':
            mouse('button_press_event', 0); mouse('motion_notify_event', 12)
        some = []
        for k in range(9):
            canvas.axes.view_init(20, 10 * k); began = time.monotonic(); canvas.draw(); some.append(time.monotonic() - began)
        times[state] = 1e3 * float(np.median(some))
    mouse('button_release_event', 12); pause(.1)
    print(f'{len(mesh):8} triangles: shown {done} after {took:5.2f} s, window stood still {1e3 * still:4.0f} ms, then {1e3 * later:4.0f} ms; {canvas.model.group("body").display_count:6} drawn; a picture takes {times["at rest"]:4.0f} ms at rest, {times["turning"]:4.0f} ms turning', flush=True)
sys.stdout.flush(); os._exit(0)
