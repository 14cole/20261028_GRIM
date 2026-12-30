"""example_rocket.py CHECKOUT OUT.npz [GHZ=3] [round]: the example rocket of the PO Solver tab (bare metal) through the tab's own entry, every azimuth from -180 to 179 in steps of 0.5 at elevations 0 and 10: levels and time.
example_rocket.py compare OLD.npz NEW.npz: how many looks moved, and by how much."""
import os
import sys
import tempfile
import time

sys.dont_write_bytecode = True
import numpy as np

if sys.argv[1] == 'compare':
    old, new = (np.load(p) for p in sys.argv[2:4])
    d = new['db'] - old['db']
    print(f"{sys.argv[2].rsplit('/', 1)[-1]} -> {sys.argv[3].rsplit('/', 1)[-1]}: {float(old['seconds']):.0f} -> {float(new['seconds']):.0f} s")
    az = old['azimuths']
    off = np.abs((az - 90 + 180) % 360 - 180)                                    # the nose points at +y
    for f, ghz in enumerate(old['ghz']):
        for p, name in enumerate(('VV', 'HH')):
            each = [f"{low}-{high}: {(abs(d[(off >= low) & (off < high)][:, :, f, p]) > 1).mean():4.0%} {(abs(d[(off >= low) & (off < high)][:, :, f, p]) > 3).mean():4.0%} {10*np.log10((10**(new['db'][(off >= low) & (off < high)][:, :, f, p]/10)).mean()/(10**(old['db'][(off >= low) & (off < high)][:, :, f, p]/10)).mean()):+5.1f} dB"
                    for low, high in ((0, 30), (30, 75), (75, 105), (105, 150), (150, 181))]
            print(f'   {ghz:g} GHz {name}: share of looks that moved by more than 1 dB, more than 3 dB, and the average, by degrees off the nose | ' + ' | '.join(each) + f' | all: most {abs(d[:, :, f, p]).max():.1f} dB')
    raise SystemExit
tree = sys.argv[1]
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.geometry.surface import read_surface_blocks
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh

ghz = [float(a[4:]) for a in sys.argv if a.startswith('GHZ=')] or [3.]
mesh = tree + '/GRIM_Backend/po/example/rocket.exo'
azimuths, elevations = np.arange(-180., 180., .5), [0., 10.]
with tempfile.TemporaryDirectory() as folder:
    names = read_surface_blocks(mesh)[1] if len(read_surface_blocks(mesh)) == 2 else None
    start = time.time()
    out = estimate_body_from_mesh(mesh, units='inches', output_grim=os.path.join(folder, 'a.grim'), frequencies_ghz=ghz, azimuths_deg=azimuths, elevations_deg=elevations, round_body='round' in sys.argv)
    seconds = time.time() - start
    grid = RcsGrid.load(str(out['output']))
    pols = [str(p).upper() for p in grid.polarizations]
    db = 10 * np.log10(np.maximum(np.asarray(grid.rcs_power, float), 1e-30))[..., [pols.index('VV'), pols.index('HH')]]
np.savez(sys.argv[2], db=db, azimuths=azimuths, ghz=np.array(ghz), seconds=seconds)
print(f"{tree.rstrip('/').rsplit('/', 1)[-1]}: {seconds:.1f} s for {len(azimuths) * 2} looks at {ghz} GHz{', round body with GHOST' if 'round' in sys.argv else ''}; warnings: {out['warnings']}")
