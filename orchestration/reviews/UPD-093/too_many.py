"""The PO Solver tab with a rocket that carries 1,200 thin patches (270,720 triangles): what its view shows, and which errors it raises.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-093/too_many.py [PICTURE]
"""
import faulthandler
import os
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 90)), exit=True)          # says where it hangs
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE), str(HERE.parent / 'UPD-073'), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtWidgets import QMessageBox
from hand import browse, pause
from how_many import cases
from window import open_window, settle, work
from tests.test_assembly_surface_files import write_exodus

for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
errors = []
sys.excepthook = lambda kind, value, trace: errors.append(''.join(traceback.format_exception(kind, value, trace)[-4:]))
window = open_window(1400, 860); settle(window, .2)
window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .3)
page, name = window.po_solver.workspace, 'rocket with 60 x 20 thin patches'
mesh = cases[name]
nodes, corner = np.unique(np.round(mesh.reshape(-1, 3), 9), axis=0, return_inverse=True); corner = corner.reshape(-1, 3)
first = len(mesh) - 1200 * 192
write_exodus(work / 'patches.exo', nodes, [(1, 'TRI3', corner[:first]), (2, 'TRI3', corner[first:])], ['rocket', 'patches'])
began = time.monotonic(); browse(page, work / 'patches.exo', wait=False)
done, still = pause(60, lambda: page._survey is not None and page._survey.blocks is not None and 'body' in page.canvas.model.group_ids)
print(f'read: {done}, after {time.monotonic() - began:.1f} s, the window stood still for {1e3 * still:.0f} ms at most')
pause(1.)
group = page.canvas.model.group('body')
print('triangles in the view:', group.display_count, '| colors:', len(np.atleast_2d(group.style['color'])), '| closed:', None if group.style.get('closed') is None else len(group.style['closed']))
try:
    page.canvas.draw(); print('the view is drawn')
except Exception as error:
    print('DRAWING FAILS:', type(error).__name__, str(error)[:200])
print('errors that the window met:', len(errors)); print(errors[0][-600:] if errors else '')
if len(sys.argv) > 1:
    Path(sys.argv[1]).parent.mkdir(parents=True, exist_ok=True); window.grab().save(sys.argv[1])
sys.stdout.flush(); os._exit(0)
