"""UPD-123 and 124: the folder for the check on a real PC.

    PYTHONPATH=orchestration/checks python pc_files.py CHECKOUT FOLDER

The rocket's files (rocket_files.py), expected.npz (the vehicle that CHECKOUT builds from them), expected_po.npz (rocket.stl in the PO Solver, its round body solved by GHOST),
three targets for an ISAR image, and two almost equal runs for the I/Q views. pc/same.py compares.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE, tree, folder = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
subprocess.run([sys.executable, str(HERE / 'rocket_files.py'), str(tree), str(folder)], check=True)
out = Path(tempfile.mkdtemp())
subprocess.run([sys.executable, str(HERE / 'rocket_window.py'), str(tree), str(out), str(folder)], check=True, env=dict(os.environ, QT_QPA_PLATFORM='offscreen'))
sys.path[1:1] = [str(tree), str(tree / 'tools/GHOST')]
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh


def keep(path, name):
    """Only the numbers, without the paths of this machine."""
    built = RcsGrid.load(str(path))
    np.savez_compressed(folder / name, field=np.asarray(built.rcs), azimuths=built.azimuths, elevations=built.elevations, frequencies=built.frequencies,
                        polarizations=np.array([str(p) for p in built.polarizations]))


keep(out / 'built.grim', 'expected.npz')
estimate_body_from_mesh(folder / 'rocket.stl', units='inches', output_grim=out / 'po.grim', frequencies_ghz=[1.5], azimuths_deg=np.arange(0., 360., 5.), elevations_deg=[0.], round_body=True)
keep(out / 'po.grim', 'expected_po.npz')

UNITS = dict(azimuth='deg', elevation='deg', frequency='GHz')
az, f = np.linspace(-6., 6., 49), np.linspace(8., 12., 41)
a, k = np.radians(az)[:, None], 2 * np.pi * f / .299792458
# Across range, down range in meters, size. The phase law of data that declare none.
field = sum(size * np.exp(-2j * k * (x * np.sin(a) + y * np.cos(a))) for x, y, size in ((0., 0., 1.), (.3, .2, .8j), (-.2, .35, -.5)))
RcsGrid(az, [0.], f, ['VV'], rcs=field[:, None, :, None], units=UNITS).save(str(folder / 'targets.grim'))
f = np.linspace(8., 12., 21)
for number, change in enumerate((0., 1e-5)):
    RcsGrid([0.], [0.], f, ['HH'], rcs=(np.exp(2j * f) * (1. + change * (1. + 1j)))[None, None, :, None], units=UNITS).save(str(folder / f'run_{number}.grim'))
print('folder:', ', '.join(f'{path.name} {path.stat().st_size // 1024} KB' for path in sorted(folder.iterdir())))
