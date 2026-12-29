"""Exact: a metal tube with and without a groove around it (GHOST's round-body solver). Model: the same groove as a line in Assembly."""
import os, shutil, tempfile, warnings, sys
from pathlib import Path
import numpy as np
from ref import *
from GRIM_Backend.assembly.headless import Vehicle
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.runs.inputs import load_geometry_snapshot
W = 'w14'; shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
GHZ, WAVE = 10., .0299792458
RADIUS, HALF, PLATE = 1.5*WAVE, 2.5*WAVE, 3*WAVE
wide, deep, z = .2*WAVE, .2*WAVE, .5*WAVE
ASPECTS = np.array([0., .05, .5, 1, 2, 3, 5, 10, 20, 30, 45, 60, 75, 90, 105, 120])
def snapshot(points):
    text = "title: b\nsegment: body 2\nproperties: 2 -20 0 0 0\n" + "".join(f"{a[0]:.12g} {a[1]:.12g} {b[0]:.12g} {b[1]:.12g}\n" for a, b in zip(points, points[1:]))
    with tempfile.TemporaryDirectory(dir='.') as folder:
        path = os.path.join(folder, "body.geo"); Path(path).write_text(text); found = load_geometry_snapshot(path, {})
    return found[0] if isinstance(found, tuple) else found
amp = lambda out: {p: np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in out['co_solved_samples'][p]]) for p in ('VV', 'HH')}
warnings.simplefilter('ignore')
front, back = [(0., HALF), (RADIUS, HALF), (RADIUS, z+wide/2)], [(RADIUS, z-wide/2), (RADIUS, -HALF), (0., -HALF)]
floor = [(RADIUS-deep, z+wide/2), (RADIUS-deep, z-wide/2)]
a, b = (amp(solve_monostatic_rcs_bor(snapshot(front+m+back), [GHZ], list(ASPECTS), geometry_units='meters', workers=1)) for m in (floor, []))
exact = {p: a[p]-b[p] for p in a}
cuts = np.arange(0, 180.1, 3.); k = 2*np.pi*GHZ*1e9/C0; slants = np.unique(np.round(np.r_[np.linspace(.5, 1, 6)], 3))*GHZ
top = [(-PLATE, 0.), (-wide/2, 0.)], [(wide/2, 0.), (PLATE, 0.)]; fl = [(-wide/2, -deep), (wide/2, -deep)]; around = [(PLATE, -WAVE), (-PLATE, -WAVE), (-PLATE, 0.)]
c, d = (solve_monostatic_rcs_2d(snapshot(top[0]+m+top[1]+around), list(slants), list(cuts), geometry_units='meters') for m in (fl, []))
rows = lambda o, p: np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in o['co_solved_samples'][p]])
key = [(r['frequency_ghz'], r['theta_scat_deg'] if 'theta_scat_deg' in r else r.get('azimuth_deg')) for r in c['co_solved_samples']['VV']]
n2 = {p: (rows(c, p)-rows(d, p)).reshape(len(slants), len(cuts)) for p in ('VV', 'HH')}; assert key[1][0] == key[0][0]
F2 = np.stack([n2['VV'].T, n2['HH'].T], -1)[:, None]; write(f'{W}/groove.grim', cuts, [0.], slants, F2, pols=('VV', 'HH'), quantity='sigma_2d', history='a coherent-subtract b')
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assembly_round.py')).read(); rng = np.random.default_rng(1); exec(src[src.index("def revolve("):src.index("def report(")])
facet(f'{W}/tube.facet', revolve([(0, -HALF), (RADIUS, -HALF), (RADIUS, HALF), (0, HALF)], 180))
s = np.linspace(0, 2*np.pi, 181); ring = np.stack([RADIUS*np.sin(s), 0*s+z, RADIUS*np.cos(s)], -1); ring[-1] = ring[0]
open(f'{W}/ring.csv', 'w').write('x,y,z\n' + '\n'.join(','.join(f'{v:.12g}' for v in p) for p in ring))
az = np.sort(90.-ASPECTS); Bf = np.zeros((len(az), 1, 1, 4), complex); Bf[..., :2] = 1e-9; write(f'{W}/body.grim', az, [0.], [GHZ], Bf)
# the drawing's +x is to the right of the line seen from outside; the groove is the same both ways
model = {}
for slant in (True, False):
    V = Vehicle(f'{W}/body.grim', f'{W}/tube.facet', units='meters'); V.add_line(f'{W}/groove.grim', f'{W}/ring.csv', correct_slant=slant); V.build(f'{W}/v{slant}.grim')
    pols, F = read(f'{W}/v{slant}.grim')[3:]; model[slant] = (F-Bf)[::-1][:, 0, 0]        # back to the order of ASPECTS
db = lambda x: 10*np.log10(4*np.pi*np.abs(x)**2+1e-30)
print('degrees off the nose      ', *(f'{x:7g}' for x in ASPECTS))
for e, m, what in (('HH', 'VV', 'E across the axis plane (VV)'), ('VV', 'HH', 'E in the axis plane (HH)')):
    print(what); print('  exact, dBsm             ', *(f'{x:7.1f}' for x in db(exact[e])))
    for slant in (True, False):
        q = model[slant][:, pols.index(m)]; r = q/exact[e]
        print(f'  line, slant {str(slant):5s} dBsm   ', *(f'{x:7.1f}' for x in db(q))); print('     phase off, degrees   ', *(f'{x:7.0f}' for x in np.degrees(np.angle(r)) if True))
