"""UPD-122: a vehicle that the version before saved opens in the new one, in the window and without it, and gives the same field bit for bit.

    PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python saved_vehicle.py make FOLDER     # in the version before
    PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python saved_vehicle.py open FOLDER     # in the new one, on a copy of the folder

The vehicle has a body with its mesh, two lines from a CSV, and a point on both sides.
"""
import importlib
import os
import shutil
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
warnings.simplefilter('ignore')
import numpy as np

import GRIM_Backend.ui

root = Path(next(iter(importlib.import_module('GRIM_Backend').__path__))).resolve().parent
moved = (root / 'GRIM_Backend/tests/test_assembly_grim.py').is_file()
grim = importlib.import_module('GRIM_Backend.tests.test_assembly_grim' if moved else 'tests.test_assembly_grim')
what, folder = sys.argv[1], Path(sys.argv[2]).resolve()


def field(path):
    data = np.load(path, allow_pickle=False)
    return {name: data[name] for name in data.files if data[name].ndim and data[name].dtype.kind in 'fciuU'}


def compare(name, one, two):
    same = one.keys() == two.keys() and all(np.array_equal(one[k], two[k], equal_nan=one[k].dtype.kind in 'fc') for k in one)
    print('right' if same else 'WRONG', name, {k: one[k].shape for k in one})
    return same


t = grim.PanelGuidance('setUp')
t.setUp()
if what == 'make':
    t.body_and_mesh()
    t.add_seam()
    t.add_button([0.2, 0.1, 0.0], [1, 0, 0])
    t.panel._change_part_settings('point', mirror=True)
    t.wait()
    t.panel.build_button.click()
    t.wait()
    print(t.panel.status_label.text())
    t.panel.save_recipe_path(t.dir / 'older.assembly.json')
    shutil.rmtree(folder, ignore_errors=True)
    shutil.copytree(t.dir, folder)
    print('made', sorted(f.name for f in folder.iterdir() if f.is_file()))
else:
    before = {name: field(folder / name) for name in ('body_vehicle.grim', 'body_parts.grim')}
    work = Path(tempfile.mkdtemp()) / 'vehicle'
    shutil.copytree(folder, work)
    for name in before:
        (work / name).unlink()
    t.panel.load_recipe_path(work / 'older.assembly.json')
    t.wait()
    print('parts:', [(part.kind, part.label, part.placed, part.problem) for part in t.panel.vehicle_parts()])
    t.panel.build_button.click()
    t.wait()
    print(t.panel.status_label.text())
    fine = [compare(f'built in the window: {name}', before[name], field(work / name)) for name in before]
    for name in before:
        (work / name).unlink()
    run = subprocess.run([sys.executable, '-m', 'GRIM_Backend.assembly.headless', '--quiet', 'run', str(work / 'older.assembly.json'), '--acknowledge-warnings'],
                         cwd=root, env=dict(os.environ, PYTHONPATH=''), capture_output=True, text=True)
    print('without the window: ended with', run.returncode, run.stdout.strip()[-200:], run.stderr.strip()[-300:])
    fine += [compare(f'built without the window: {name}', before[name], field(work / name)) for name in before]
    print('ALL RIGHT' if all(fine) else 'NOT ALL RIGHT')
sys.stdout.flush()
os._exit(0)
