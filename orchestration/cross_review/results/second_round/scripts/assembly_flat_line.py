"""A groove along the flat top of a slab and one along its flat bottom, at elevations around 0: what GRIM adds, against the exact 2-D solution of the slab with and without the groove."""
import os, shutil, sys, tempfile, warnings, json
from pathlib import Path
import numpy as np
warnings.simplefilter('ignore')
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from GRIM_Backend.assembly.headless import Vehicle, prepare_recipe
from GRIM_Backend.datasets.grid import RcsGrid
GHZ, L, H, w, h, SPAN = 4., .36, .08, .010, .014, .6
angles = [-2., -1., -.25, -.1, 0., .1, .25, 1., 2., 5., 20.]+[float(x) for x in range(30, 151, 10)]+[160., 175., 178., 179., 179.75, 179.9, 180., 180.1, 180.25, 181., 182.]
def solve(section):
    text = 'title: slab\nsegment: slab 2\nproperties: 2 -20 0 0 0\n'+''.join(f'{a[0]:.12g} {a[1]:.12g} {b[0]:.12g} {b[1]:.12g}\n' for a, b in zip(section, section[1:]))+'IBCS_Resistances:\nDielectrics:\n'
    with tempfile.TemporaryDirectory(dir='.') as folder:
        path = Path(folder)/'s.geo'; path.write_text(text); snapshot = load_geometry_snapshot(str(path), {})
    out = solve_monostatic_rcs_2d(snapshot[0] if isinstance(snapshot, tuple) else snapshot, [GHZ], angles, geometry_units='meters')
    return {p: np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in out['co_solved_samples'][p]]) for p in ('VV', 'HH')}, out
rest = [[L/2, -H], [-L/2, -H], [-L/2, 0]]
grooved, _ = solve(np.array([[-L/2, 0], [-w/2, 0], [-w/2, -h], [w/2, -h], [w/2, 0], [L/2, 0]]+rest)); plain, out = solve(np.array([[-L/2, 0], [L/2, 0]]+rest))
diff = {p: grooved[p]-plain[p] for p in grooved}; db = lambda x: 10*np.log10(np.maximum(np.abs(x), 1e-30))
exact = {p: db(np.abs(SPAN/(4*np.pi)*diff[p])**2*4*np.pi) for p in diff}
print('exact, a line of 0.6 m seen square, dBsm:', {a: (round(float(exact['VV'][i]), 1), round(float(exact['HH'][i]), 1)) for i, a in enumerate(angles) if abs(a) <= 2}, '(VV, HH)')
# The user's way: two GHOST results saved, subtracted in CEM Tools, the difference put on a line in Assembly.
import inspect
from ghost_backend.io.grim import export_result_to_grim
from ghost_backend.data_tools.cem_tools import grim_native as g
from ref import write, box, facet, read
work = Path(os.environ.get('FILES', 'flat')).resolve(); shutil.rmtree(work, ignore_errors=True); work.mkdir()
for name, sec in (('grooved', [[-L/2, 0], [-w/2, 0], [-w/2, -h], [w/2, -h], [w/2, 0], [L/2, 0]]+rest), ('plain', [[-L/2, 0], [L/2, 0]]+rest)):
    export_result_to_grim(solve(np.array(sec))[1], str(work/f'{name}.grim'))
one, two = (g.load_grim(work/f'{n}.grim') for n in ('grooved', 'plain'))
left = g.subtract_payloads(one, two, featured_label='grooved', clean_label='plain')
try: g.save_grim_atomic(work/'groove.grim', left)
except TypeError: g.save_grim_atomic(left, work/'groove.grim')
els = np.array([-1., -.25, -.1, 0., .1, .25, 1.]); azs = np.arange(0., 360., 3.)
write(str(work/'body.grim'), azs, els, [GHZ], np.full((len(azs), len(els), 1, 4), 1e-9+0j))
mesh = box(.8, 1., .2, n=2); facet(str(work/'m.facet'), mesh); lo, hi = np.min(np.asarray(mesh).reshape(-1, 3), 0), np.max(np.asarray(mesh).reshape(-1, 3), 0); print('mesh from', lo, 'to', hi)
for side, z in (('top', hi[2]), ('bottom', lo[2])):
    (work/f'{side}.csv').write_text(f'x,y,z\n{-SPAN/2},0,{z}\n{SPAN/2},0,{z}\n')
    v = Vehicle(str(work/'body.grim'), str(work/'m.facet'), units='meters'); v.add_line(str(work/'groove.grim'), str(work/f'{side}.csv')); v.build(str(work/f'{side}_out.grim'))
    az, el, f, pols, F = read(str(work/f'{side}_out.grim')); s = db(4*np.pi*np.abs(F-1e-9)**2); i = int(np.argmin(np.abs(np.asarray(az)-90)))
    print(f'{side:6} seen square to the line; elevation', *(f'{e:7g}' for e in el)); print('       GRIM VV dBsm                         ', *(f'{x:7.1f}' if x > -150 else '   none' for x in s[i, :, 0, pols.index("VV")])); print('       GRIM HH dBsm                         ', *(f'{x:7.1f}' if x > -150 else '   none' for x in s[i, :, 0, pols.index("HH")]))
    if side == 'top': look = [angles.index(180.-e) if 180.-e in angles else angles.index(e) for e in el]
    print('       exact (slab with minus without) VV   ', *(f"{exact['VV'][angles.index(e if side == 'top' else -e)]:7.1f}" for e in el))
