"""The Assembly tab when the disk is full: a build, Save as, Save copy; and the point files that stay in GRIM's own folder after edits."""
import os, sys, time
from pathlib import Path
from probe_kit import Probe, leave
import numpy as np
p = Probe('full', limit=100); window = p.window(); window._confirm_python_script_close = lambda *_: True
from PySide6.QtWidgets import QApplication, QLabel
from ref import write
from GRIM_Backend.assembly.headless import Vehicle
base = Path(os.environ['FILES']); tiny = Path(os.environ['TINY']); [f.unlink() for f in tiny.iterdir() if f.is_file()]; work = Path('w').resolve(); work.mkdir(exist_ok=True)
az = np.arange(0., 360., 1.); els = np.arange(-5., 6.); F = np.full((len(az), len(els), 1, 4), .1+0j); write(str(work/'body.grim'), az, els, [4.], F)
v = Vehicle(str(work/'body.grim'), str(base/'m.facet'), units='meters'); v.add_line(str(base/'groove.grim'), str(base/'top.csv')); v.save(str(work/'v.assembly.json'))
names = [window.main_tabs.tabText(i) for i in range(window.main_tabs.count())]; window.main_tabs.setCurrentIndex(next(i for i, n in enumerate(names) if n.startswith('Assembly'))); QApplication.processEvents()
space, panel = window.assembly_workspace, window.feature_assembly_panel; results = space.response_comparison; idle = lambda: panel._thread is None and not panel.job_is_running() and results._thread is None and results._pending is None
panel.load_recipe_path(str(work/'v.assembly.json')); p.pump(idle, 40, 'the vehicle')
(tiny/'filler').write_bytes(b'x'*(1500*1024-12288)); print('free on the small disk', os.statvfs(tiny).f_bavail*os.statvfs(tiny).f_frsize, 'bytes')
print([a.text() for a in panel.file_button.menu().actions()])
def said(): return repr(panel.status_label.text()), [d[:330] for d in p.dialogs[-2:]]
panel.output_picker.edit.setText(str(tiny/'out.grim')) if hasattr(panel.output_picker, 'edit') else panel.output_picker.set_path(str(tiny/'out.grim')); QApplication.processEvents()
p.dialogs.clear(); panel.build_button.click(); p.pump(idle, 60, 'the build'); time.sleep(.2); p.pump(idle, 10, 'x'); print('BUILD:', *said()); print('   left on the disk:', sorted(f.name for f in tiny.iterdir()))
p.dialogs.clear(); p.files.append(str(tiny/'second.assembly.json')); panel.save_vehicle_as_action.trigger(); p.pump(idle, 20, 'save as'); print('SAVE AS:', *said()); print('   left on the disk:', sorted(f.name for f in tiny.iterdir()))
p.dialogs.clear(); p.files.append(str(tiny/'copy')); panel.save_copy_action.trigger(); p.pump(idle, 30, 'copy'); print('COPY:', *said()); print('   left on the disk:', sorted(str(f.relative_to(tiny)) for f in tiny.rglob('*')))
home = Path.home(); own = [f for f in home.rglob('*.csv')]; print('CSV files in GRIM\'s own folders:', len(own), [str(f.relative_to(home)) for f in own[:6]]); print('problems', p.problems[:3]); leave(0)
