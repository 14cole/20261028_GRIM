"""Finding 1: a solid with a lid of triangle shells, for every numbering of its nodes and both diagonals of the lid."""
import os, sys, itertools, tempfile
from pathlib import Path
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
import numpy as np
from tests.test_assembly_surface_files import CORNERS, write_exodus, area
from ghost_backend.geometry.surface import read_surface_blocks
from ghost_backend.assembly import mesh_estimate as m
d = Path(tempfile.mkdtemp()); f = str(d/'x.exo'); seen = {}
print('corners', CORNERS.tolist())
rng = np.random.default_rng(1)
perms = [np.arange(8), np.array([0,1,2,3,4,5,7,6])] + [rng.permutation(8) for _ in range(60)]
for i, p in enumerate(perms):
    where = CORNERS[np.argsort(p)]          # node p[k] stands at corner k
    for name, lid in (('4-6', [[4,5,6],[4,6,7]]), ('5-7', [[4,5,7],[5,6,7]])):
        if os.path.exists(f): os.remove(f)
        write_exodus(f, where, [(1,'HEX8',[p]), (2,'TRISHELL3',p[lid])], ['base','lid'])
        t, b, n = read_surface_blocks(f); key = (len(t), round(float(area(t)),3)); seen.setdefault((name,key),[]).append(i)
        if i < 2: print(p, 'diagonal', name, 'triangles', len(t), 'area', area(t))
print({k: len(v) for k, v in seen.items()})
os.remove(f); write_exodus(f, CORNERS, [(1,'HEX8',[np.arange(8)]), (2,'SHELL4',np.array([[4,5,6,7]]))], ['base','lid']); t,b,n = read_surface_blocks(f); print('one SHELL4 lid', len(t), area(t))
ram = d/'ram.csv'; ram.write_text('frequency_hz,resistance_ohm,reactance_ohm\n2e9,120,150\n4e9,120,150\n')
for i, p in enumerate(perms[:2]):
    os.remove(f); write_exodus(f, CORNERS[np.argsort(p)], [(1,'HEX8',[p]), (2,'TRISHELL3',p[[[4,5,7],[5,6,7]]])], ['base','lid'])
    for coat in (None, {'base': '', 'lid': str(ram)}):
        out = str(d/f'o{i}{bool(coat)}.grim')
        r = m.estimate_body_from_mesh(mesh=f, units='meters', frequencies_ghz=(3.,), azimuths_deg=(0.,), elevations_deg=(90.,), output_grim=out, **({'block_coatings': coat} if coat else {}))
        from GRIM_Backend.datasets.grid import RcsGrid
        g = RcsGrid.load(out); print(i, 'coated' if coat else 'metal', dict(zip(g.polarizations, np.round(10*np.log10(g.rcs_power[0,0,0]+1e-30),4))), r['warnings'])
