"""box_on_ledge.py CHECKOUT [GHZ=3] [FLARE=20] [LEDGE=2] | CONE=45 [GAP=1.8]: two solids through the whole run of the tab, with and without "Solve the round body with GHOST", against GHOST's exact solution of the outline.
Either the tube and the flare of flare_levels.py, or the tube and the nose cone of cone_with_gap.py with GAP mm between them; there the exact solution is that of the body without the gap."""
import os, sys, tempfile, pathlib, struct, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
tree = sys.argv[1]; opt = dict(a.split('=') for a in sys.argv[2:]); ghz, lean, mm = (float(opt.get(k, v)) for k, v in (('GHZ', 3), ('FLARE', 20), ('LEDGE', 2)))
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation import round_body as rb
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
from GRIM_Backend.datasets.grid import RcsGrid
def turned(line, n=72):
    a = 2 * np.pi * np.arange(n) / n; ring = [np.stack([r * np.cos(a), r * np.sin(a), np.full(n, z)], axis=1) for r, z in line]; got = []
    for one, two in zip(ring[:-1], ring[1:]):
        for i in range(n):
            j = (i + 1) % n; got += [t for t in ((one[i], one[j], two[j]), (one[i], two[j], two[i])) if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-12]
    return np.array(got)
start = .1 - mm * 1e-3; k = np.tan(np.radians(lean)); nose = [(.1 * np.cos(s) if s < 1.57 else 0., .4 * np.sin(s)) for s in np.linspace(0, np.pi / 2, 13)]
rear, tube = [(0., -1.6), (start + .2 * k, -1.6), (start, -1.4)], [(.1, -1.4), *nose]
line = np.array([*rear, *(tube if mm else tube[1:])]); two = np.concatenate([turned([*rear, (0., -1.4)]), turned([(0., -1.4), *tube])])
what = f'flare {lean:g}, ledge {mm:g} mm'
if 'CONE' in opt:
    cone, gap = float(opt['CONE']), float(opt.get('GAP', 1.8)); top = 2. - .1 / np.tan(np.radians(cone)); line = np.array([(0., 0.), (.1, 0.), (.1, top), (0., 2.)]); what = f'nose cone {cone:g}, gap {gap:g} mm'
    two = np.concatenate([turned([(0., 0.), (.1, 0.), (.1, top), (0., top)]), turned([(0., top), (.1, top), (0., 2.)]) + [0., 0., gap * 1e-3]])
# In the tab's frame the axis lies along x, the nose at +x: azimuth 0 looks at the nose.
two = two[:, :, [2, 0, 1]]
AZ = np.arange(0., 180.1, 1.); a = np.radians(AZ); looks = np.stack([np.sin(a), np.zeros(len(a)), np.cos(a)], axis=1)
exact = np.asarray(rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), line[::-1], np.zeros(len(line) - 1, int), 1., 0., 72), looks, [ghz]))[:, 0, 1::-1]
exact = 20 * np.log10(np.abs(exact) + 1e-12) + 10 * np.log10(4 * np.pi)
with tempfile.TemporaryDirectory() as folder:
    stl = pathlib.Path(folder) / 'two.stl'
    with open(stl, 'wb') as f:
        f.write(b'two'.ljust(80)); f.write(struct.pack('<I', len(two)))
        for t in two.astype('<f4'): n = np.cross(t[1] - t[0], t[2] - t[0]); n /= np.linalg.norm(n); f.write(n.astype('<f4').tobytes() + t.tobytes() + b'\0\0')
    for box in (False, True):
        out = pathlib.Path(folder) / f'out{box}.grim'
        r = estimate_body_from_mesh(str(stl), units='meters', output_grim=str(out), frequencies_ghz=[ghz], azimuths_deg=list(AZ), elevations_deg=[0.], round_body=box)
        grid = RcsGrid.load(str(out)); p = [list(grid.polarizations).index(x) for x in ('VV', 'HH')]
        got = 10 * np.log10(np.asarray(grid.rcs_power)[:, 0, 0, :][:, p] + 1e-24)
        say = []
        for c, name in enumerate(('VV', 'HH')):
            e = exact[:, c]; strong = e > e.max() - 40; d = np.abs(got[:, c] - e)[strong]; say.append(f'{name} within 3 dB {100 * (d <= 3).mean():.0f}%, most {d.max():.1f} dB')
        print(f"{tree.split('/')[-1]}, {ghz:g} GHz, {what}, check box {'on ' if box else 'off'}: {'; '.join(say)}; warnings {r['warnings']}", flush=True)
