"""The estimate of coated round bodies from a mesh against GHOST's exact solver for them, with shapes and impedances the submission didn't use.

    round_bodies.py CHECKOUT [BODY,BODY]

A round edge is seen at every slant, which prisms.py can't show. The sphere has no edge at all. Largest difference of the average level in
each range of looks, in dB, VV and HH; metal is there for comparison. Near the nose and tail of pointed bodies the estimate leaves out what
travels along the skin, so only the looks from 30 to 150 degrees are judged there. A round body of 377 ohm returns nothing along its axis, so
ranges in which both levels lie 35 dB below metal count as right. About six minutes on four cores, a minute for `frustum`.
"""
import math
import os
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
TREE = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(TREE), str(TREE / 'tools/GHOST')]
import numpy as np

F, WAVE, SIDES = 6., .299792458 / 6, 120
ASPECTS = np.arange(0., 180.5, 1.)
OHM = {'metal': None, '60-200j': 60 - 200j, '900+300j': 900 + 300j, '377': 377 + 0j, '40+90j': 40 + 90j}
arc = [(2 * math.sin(t), 2 * math.cos(t)) for t in np.linspace(0, math.pi, 61)]
# (radius, height) in wavelengths, from the upper end down.
BODIES = {
    'sphere': ([(max(r, 0.), z) for r, z in arc], (0, 180)),
    'frustum': ([(0, 2), (.8, 2), (2, -2), (0, -2)], (0, 180)),
    'chamfered cylinder': ([(0, 2.5), (1, 2.5), (1.6, 1.9), (1.6, -1.9), (1, -2.5), (0, -2.5)], (0, 180)),
    'double cone': ([(0, 3), (1.5, 0), (0, -2.2)], (30, 150)),
    'tilted-rim disc': ([(0, .4), (2.2, .4), (2.6, -.1), (0, -.1)], (0, 180)),
}


def mesh(profile):
    """Rings of triangles, fine enough along the line for the curved skin around it."""
    fine = [profile[0]]
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        n = max(1, math.ceil(math.hypot(r1 - r0, z1 - z0) / .25))
        fine += [(r0 + (r1 - r0) * i / n, z0 + (z1 - z0) * i / n) for i in range(1, n + 1)]
    turn = 2 * np.pi * np.arange(SIDES) / SIDES
    ring = np.array([np.stack([r * np.cos(turn), r * np.sin(turn), np.full(SIDES, z)], 1) for r, z in fine])
    a, b = ring[:-1], ring[1:]
    c, d = np.roll(b, -1, 1), np.roll(a, -1, 1)
    out = np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])
    area = np.linalg.norm(np.cross(out[:, 1] - out[:, 0], out[:, 2] - out[:, 0]), axis=1)
    return out[area > 1e-9 * area.max()] * WAVE


def exact(profile, ohm):
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.runs.inputs import load_geometry_snapshot
    text = (f'title: b\nsegment: body 2\nproperties: 2 -20 {0 if ohm is None else 20} 0 0\n' + ''.join(
        f'{a[0] * WAVE:.12g} {a[1] * WAVE:.12g} {b[0] * WAVE:.12g} {b[1] * WAVE:.12g}\n' for a, b in zip(profile, profile[1:]))
        + 'IBCS_Resistances:\n' + ('' if ohm is None else f'20 constant {ohm.real:g} {ohm.imag:g} 0 0\n') + 'Dielectrics:\n')
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'body.geo'
        path.write_text(text)
        snapshot = load_geometry_snapshot(str(path), {})
    solved = solve_monostatic_rcs_bor(snapshot[0] if isinstance(snapshot, tuple) else snapshot, [F], list(ASPECTS), geometry_units='meters')
    return np.abs([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in solved['co_solved_samples'][pol]] for pol in ('VV', 'HH')])


def one(job):
    from ghost_backend.assembly.mesh_estimate import MeshBody, MeshShape
    name, ohm = job
    profile, started = BODIES[name][0], time.time()
    t = np.radians(ASPECTS)
    looks = np.stack([np.sin(t) * math.cos(.004), np.sin(t) * math.sin(.004), np.cos(t)], 1)
    options = {} if OHM[ohm] is None else dict(impedance=np.array([OHM[ohm] / 376.730313668]))
    try:
        guess = np.abs(MeshBody(MeshShape(mesh(profile))).fields(looks, [F], workers=1, **options)[:, 0, :2].T)
    except Exception as error:
        return name, ohm, None, f'{type(error).__name__}: {error}', time.time() - started
    try:
        return name, ohm, guess, exact(profile, OHM[ohm]), time.time() - started
    except ValueError as error:                     # a limit of the exact solver, which says nothing about the estimate
        return name, ohm, guess, f'the exact solver stops: {error}', time.time() - started


if __name__ == '__main__':
    chosen = sys.argv[2].split(',') if len(sys.argv) > 2 else list(BODIES)
    wrong, metal = 0, {}
    print('estimate less exact, average level in dB, VV/HH, by degrees from the nose')
    with ProcessPoolExecutor(min(3, os.cpu_count())) as pool:
        for name, ohm, guess, truth, seconds in pool.map(one, [(name, ohm) for name in chosen for ohm in OHM]):
            low, high = BODIES[name][1]
            if guess is None:
                wrong += 1
                print(f'LOOK {name:19s} {ohm:9s} NO RESULT, {truth}', flush=True)
                continue
            if isinstance(truth, str):
                print(f'     {name:19s} {ohm:9s} not compared, {truth[:110]}', flush=True)
                continue
            if ohm == 'metal':
                metal[name] = truth
            row, worst = [], 0.
            for a, b in ((0, 30), (30, 75), (75, 105), (105, 150), (150, 180)):
                use = (ASPECTS >= a) & (ASPECTS <= b)
                off = [10 * np.log10(np.mean(guess[p, use] ** 2) / np.mean(truth[p, use] ** 2)) for p in (0, 1)]
                row.append(f'{off[0]:+5.1f}/{off[1]:+5.1f}')
                nothing = all(np.mean(f[:, use] ** 2) < 10 ** -3.5 * np.mean(metal[name][:, use] ** 2) for f in (guess, truth))
                worst = max(worst, *map(abs, off)) if a >= low and b <= high and not nothing else worst
            bad = worst > 2
            wrong += bad and ohm != 'metal'
            print(f"{'LOOK ' if bad else '     '}{name:19s} {ohm:9s} {'  '.join(row)}  ({seconds:.0f} s)", flush=True)
    print('ALL WITHIN 2 dB' if not wrong else f'{wrong} coated cases differ by more than 2 dB or give no result')
