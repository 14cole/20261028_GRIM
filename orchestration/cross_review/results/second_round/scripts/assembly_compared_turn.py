"""Results: a saved result that counts its azimuths from -180 to 180 beside a vehicle built from 0 to 357: how much of the turn does 'Show the change from the body alone' draw?"""
import os, sys, time, shutil
from pathlib import Path
from probe_kit import Probe, leave
import numpy as np
from unittest import mock
p = Probe('variant', limit=100); window = p.window(); window._confirm_python_script_close = lambda *_: True
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from ref import write
from GRIM_Backend.assembly.headless import Vehicle
base = Path(os.environ['FILES']); work = Path('w').resolve(); work.mkdir(exist_ok=True)
az = np.arange(0., 360., 3.); els = np.array([-1., 0., 1.]); rng = np.random.default_rng(3); F = np.zeros((len(az), 3, 1, 4), complex); F[..., 0] = F[..., 1] = (1+.5*rng.normal(size=(len(az), 3, 1)))*.1
write(str(work/'body.grim'), az, els, [4.], F); turned = np.where(az >= 180, az-360, az); order = np.argsort(turned); write(str(work/'other.grim'), turned[order], els, [4.], F[order]*2)
write(str(work/'same_numbers.grim'), az, els, [4.], F*2)
v = Vehicle(str(work/'body.grim'), str(base/'m.facet'), units='meters'); v.add_line(str(base/'groove.grim'), str(base/'top.csv')); v.save(str(work/'v.assembly.json'))
names = [window.main_tabs.tabText(i) for i in range(window.main_tabs.count())]; window.main_tabs.setCurrentIndex(next(i for i, n in enumerate(names) if n.startswith('Assembly'))); QApplication.processEvents()
space, panel = window.assembly_workspace, window.feature_assembly_panel; results = space.response_comparison
panel.load_recipe_path(str(work/'v.assembly.json')); idle = lambda: panel._thread is None and not panel.job_is_running() and results._thread is None and results._pending is None
p.pump(idle, 40, 'the vehicle'); panel.build_button.click(); p.pump(lambda: idle() and results._last_result is not None, 60, 'the build'); time.sleep(.2); p.pump(idle, 20, 'results')
for name in ('same_numbers', 'other'):
    with mock.patch('GRIM_Backend.assembly.response_comparison.QFileDialog.getOpenFileName', return_value=(str(work/f'{name}.grim'), '')): results.add_variant()
    p.pump(idle, 30, 'the compared file')
results.show_difference.setChecked(True); p.pump(idle, 10, 'plot')
for line in results.axes.lines:
    if line.get_label()[0] == '_': continue
    x, y = np.asarray(line.get_xdata(), float), np.asarray(line.get_ydata(), float); print(f'{line.get_label():16} {np.isfinite(y).sum():4} of {len(az)} azimuths, from {x.min() if len(x) else "-"} to {x.max() if len(x) else "-"}; change {np.nanmin(y) if len(y) else "-":.2f} to {np.nanmax(y) if len(y) else "-":.2f} dB')
print('status', results.status.text(), '| problems', p.problems[:2]); leave(0)
