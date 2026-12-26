"""The PO Solver tab at 1280 x 720 with a rocket and two runs over different bands: the note that Plotting can't show all, and the plot in Plotting. note_picture.py FOLDER [WIDTH HEIGHT]"""
import faulthandler, os, sys, time
from pathlib import Path
faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 90)), exit=True)
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-093'), str(HERE.parent / 'UPD-073'), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtWidgets import QMessageBox
from hand import browse, pause
from rocket import rocket
from window import open_window, settle, work
from tests.test_assembly_mesh import write_stl
from tests.test_po_solver import enter_samples
for kind in ('question', 'warning', 'information', 'critical'): setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
folder = Path(sys.argv[1]); folder.mkdir(parents=True, exist_ok=True); wide, high = (int(a) for a in sys.argv[2:4]) if len(sys.argv) > 3 else (1280, 720)
window = open_window(wide, high); settle(window, .2); window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .3); page = window.po_solver.workspace
write_stl(work/'rocket.stl', np.concatenate(list(rocket(1.).values()))); browse(page, work/'rocket.stl', wait=False)
pause(60, lambda: page._survey is not None and page._survey.blocks is not None and 'body' in page.canvas.model.group_ids); pause(.3)
page.units.setCurrentIndex(page.units.findData('meters')); pause(.1)
enter_samples(page.axes['azimuths_deg'], '0, 30, 90'); enter_samples(page.axes['elevations_deg'], '0')
for name, band in (('rocket low band', '0.4:0.8:0.1'), ('rocket high band', '0.9:1.3:0.1')):
    enter_samples(page.axes['frequencies_ghz'], band); page.output.follow(str(work/f'{name}.grim')); began = time.time(); page.solve_button.click()
    pause(60, lambda: len(page.runs.runs) and not any(r.is_open() for r in page.runs.runs)); print(name, [(r.name, r.state) for r in page.runs.runs], f'{time.time()-began:.1f} s', flush=True)
for r in page.runs.runs: page.runs.tick(r, True) if page.runs.tick.__code__.co_argcount > 2 else page.runs.tick(r)
page.plot.along.setCurrentIndex(max(0, page.plot.along.findData('frequencies'))); page.plot._along_changed(); pause(.3)
print('plotted', [r.name for r in page.runs.plotted()]); page.plotting_button.click(); pause(10, lambda: not window._po_handover._timer.isActive() and not window._background_job_active()); pause(.5)
window.grab().save(str(folder/f'plotting_{wide}.png')); print('status:', window.statusBar().currentMessage() if window.statusBar() else '')
window.main_tabs.setCurrentWidget(window.po_solver); pause(.5); window.grab().save(str(folder/f'tab_{wide}.png'))
print('note shown:', page.error.isVisible(), repr(page.error.text())); print('height of the note', page.error.height(), 'needs', page.error.heightForWidth(page.error.width()))
sys.stdout.flush(); os._exit(0)
