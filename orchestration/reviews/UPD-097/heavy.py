"""The Assembly tab with a body of many small thin parts: is the body drawn, and which errors come?

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-097/heavy.py [NAME_OF_THE_BODY] [PICTURE]

NAME_OF_THE_BODY is one of UPD-093/how_many.py, by default the rocket with 60 x 20 thin patches (270,720 triangles).
"""
import faulthandler
import os
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 90)), exit=True)          # says where it hangs
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-093'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtWidgets import QMessageBox
from how_many import cases
from window import app, open_window, settle, work
from tests import test_assembly_features as shared
from tests.test_assembly_mesh import write_stl

for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
errors = []
sys.excepthook = lambda kind, value, trace: errors.append(''.join(traceback.format_exception(kind, value, trace)[-3:]))
name = sys.argv[1] if len(sys.argv) > 1 else 'rocket with 60 x 20 thin patches'
write_stl(work / 'body.stl', cases[name])
window = open_window(1400, 860); settle(window, .2)
window.main_tabs.setCurrentIndex(next(i for i in range(window.main_tabs.count()) if window.main_tabs.tabText(i).startswith('Assembly'))); settle(window, .4)
space, panel = window.assembly_workspace, window.feature_assembly_panel; canvas = space.scene_canvas
panel.surface_picker.set_path(str(work / 'body.stl')); panel.surface_picker.editing_finished.emit()
quiet, end = 0, time.monotonic() + 60
while quiet < 60 and time.monotonic() < end:
    app.processEvents(); quiet = 0 if panel.job_is_running() or panel._geometry_preview_timer.isActive() or window._background_job_active() else quiet + 1; time.sleep(.004)
groups = {key: group.display_count for key, group in canvas.model._groups.items()} if hasattr(canvas.model, '_groups') else {}
print(f'{name}: {len(cases[name]):,} triangles; in the view: {groups}')
try:
    canvas.draw(); picture = np.asarray(canvas.buffer_rgba())[..., :3].astype(int); ground = picture[2, 2]
    print(f'DRAWN: {100 * (np.abs(picture - ground).max(-1) > 12).mean():.1f} % of the picture is not the background')
except Exception as error:
    print('DRAWING FAILS:', type(error).__name__, str(error)[:200])
print(f'errors that the window met: {len(errors)}', errors[0][-400:] if errors else '')
if len(sys.argv) > 2:
    Path(sys.argv[2]).parent.mkdir(parents=True, exist_ok=True); window.grab().save(sys.argv[2])
sys.stdout.flush(); os._exit(0)
