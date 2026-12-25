"""The level exactly nose-on, where straight sides lie along the look, against GHOST's exact solver for round bodies.

    nose_on.py CHECKOUT

A cylinder with a pointed, a blunt or no nose cone, in bare metal and with the cone (or the front face) coated. Level in dBsm at 0, 0.02,
0.2 and 1 degree from the nose: the estimate, and the exact one. Between 0 and 0.02 degrees the exact level can't change. A minute.
"""
import math
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'UPD-053'))
import numpy as np
from round_bodies import F, WAVE, mesh

ASPECTS = np.array([0., .02, .2, 1.])
# (radius, height) in wavelengths from the upper end down; the first piece carries the coating.
BODIES = {'pointed nose': [(0, 5), (1.2, 2), (1.2, -3), (0, -3)], 'blunt nose': [(0, 3), (1.2, 2), (1.2, -3), (0, -3)],
          'flat front': [(0, 2), (1.2, 2), (1.2, -3), (0, -3)], 'nose and tail cone': [(0, 5), (1.2, 2), (1.2, -3), (0, -6)]}
OHM = {'bare metal': None, 'nose 120+150j': 120 + 150j, 'nose 60-200j': 60 - 200j}


def exact(line, ohm):
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.runs.inputs import load_geometry_snapshot
    text = 'title: b\n'
    for number, (a, b) in enumerate(zip(line, line[1:])):
        text += f'segment: s{number} 2\nproperties: 2 -20 {20 if ohm and not number else 0} 0 0\n{a[0] * WAVE:.12g} {a[1] * WAVE:.12g} {b[0] * WAVE:.12g} {b[1] * WAVE:.12g}\n'
    text += 'IBCS_Resistances:\n' + (f'20 constant {ohm.real:g} {ohm.imag:g} 0 0\n' if ohm else '') + 'Dielectrics:\n'
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'body.geo'
        path.write_text(text)
        snapshot = load_geometry_snapshot(str(path), {})
    solved = solve_monostatic_rcs_bor(snapshot[0] if isinstance(snapshot, tuple) else snapshot, [F], list(ASPECTS), geometry_units='meters')
    return np.abs([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in solved['co_solved_samples'][pol]] for pol in ('VV', 'HH')])


def one(job):
    from ghost_backend.assembly.mesh_estimate import MeshBody, MeshShape
    name, ohm = job
    line, t = BODIES[name], np.radians(ASPECTS)
    looks = np.stack([np.sin(t) * math.cos(.004), np.sin(t) * math.sin(.004), np.cos(t)], 1)
    more, options = {}, {}
    if OHM[ohm]:
        more, options = dict(coated_area=mesh(line[:2])), dict(impedance=np.array([OHM[ohm] / 376.730313668]))
    guess = np.abs(MeshBody(MeshShape(mesh(line), **more)).fields(looks, [F], workers=1, **options)[:, 0, :2].T)
    return name, ohm, guess, exact(line, OHM[ohm])


if __name__ == '__main__':
    level, wrong = lambda field: 10 * np.log10(4 * np.pi * np.maximum(field, 1e-12) ** 2), 0
    print('dBsm, VV, at ' + ', '.join(f'{a:g}' for a in ASPECTS) + ' degrees from the nose: estimate | exact')
    with ProcessPoolExecutor(3) as pool:
        for name, ohm, guess, truth in pool.map(one, [(name, ohm) for name in BODIES for ohm in OHM]):
            jump = level(guess[0, 0]) - level(guess[0, 1])
            off = level(guess[0, 0]) - level(truth[0, 0])
            bad = abs(jump) > 1
            wrong += bad
            print(f"{'LOOK ' if bad else '     '}{name:19s} {ohm:14s} " + ' '.join(f'{x:6.1f}' for x in level(guess[0])) + '  | '
                  + ' '.join(f'{x:6.1f}' for x in level(truth[0])) + f'   jump at exactly 0: {jump:+.1f} dB, error there {off:+.1f} dB', flush=True)
    print(f'{wrong} bodies jump by more than 1 dB within 0.02 degrees')
