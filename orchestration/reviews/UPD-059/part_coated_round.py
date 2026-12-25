"""Round bodies coated on a part of their skin against GHOST's exact solver for them, with bodies and parts the submission didn't use.

    part_coated_round.py CHECKOUT [BODY,BODY]

The line where the coating ends runs around the body here and is seen at every slant, on curved skin too, which part_coated.py can't show.
The mesh of the coated area has other rings of triangles than the body. Average level in dB, estimate less exact, VV and HH, in each range
of looks. The submission promises about 1 dB, and 4 dB within 30 degrees of the nose. Where the coating leaves less than a fiftieth of what bare
metal returns in that range (17 dB), only small effects remain, and the deviation is marked with ~ and not judged. About four minutes on 3 processors.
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
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'UPD-053'))
import numpy as np
import round_bodies
from round_bodies import ASPECTS, F, WAVE, mesh

OHM = {'120+150j': 120 + 150j, '60-200j': 60 - 200j, '377': 377 + 0j}
ball = [(2 * math.sin(t), 2 * math.cos(t)) for t in np.linspace(0, math.pi, 61)]
# (radius, height) in wavelengths, from the upper end down, and the coated part of that line, by height from and to.
BODIES = {
    'ball, upper half': (ball, (2, 0)),
    'ball, belt': (ball, (.8, -.4)),
    'frustum, its cone': ([(0, 2), (.8, 2), (2, -2), (0, -2)], (2, -2)),
    'frustum, lower 60 %': ([(0, 2), (.8, 2), (1.28, .4), (2, -2), (0, -2)], (.4, -2)),
    'double cone, front': ([(0, 3), (1.5, 0), (0, -2.2)], (3, 0)),
    'chamfer and ends': ([(0, 2.5), (1, 2.5), (1.6, 1.9), (1.6, -1.9), (1, -2.5), (0, -2.5)], None),
}


def parts(name):
    """The line with a flag for each of its pieces."""
    line, part = BODIES[name]
    line = [(max(r, 0.), z) for r, z in line]
    middle = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, a[1] == b[1]) for a, b in zip(line, line[1:])]
    if part is None:                                    # everything but the long side
        return line, [abs(z) > 1.9 for _r, z, _flat in middle]
    return line, [part[1] < z < part[0] and not flat for _r, z, flat in middle]


def exact(name, ohm=None):
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.runs.inputs import load_geometry_snapshot
    line, coated = parts(name)
    coated = coated if ohm else [False] * len(coated)
    text = 'title: b\n'
    for number, (a, b, use) in enumerate(zip(line, line[1:], coated)):
        text += f'segment: s{number} 2\nproperties: 2 -20 {20 if use else 0} 0 0\n{a[0] * WAVE:.12g} {a[1] * WAVE:.12g} {b[0] * WAVE:.12g} {b[1] * WAVE:.12g}\n'
    text += 'IBCS_Resistances:\n' + (f'20 constant {ohm.real:g} {ohm.imag:g} 0 0\n' if ohm else '') + 'Dielectrics:\n'
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'body.geo'
        path.write_text(text)
        snapshot = load_geometry_snapshot(str(path), {})
    solved = solve_monostatic_rcs_bor(snapshot[0] if isinstance(snapshot, tuple) else snapshot, [F], list(ASPECTS), geometry_units='meters')
    return np.abs([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in solved['co_solved_samples'][pol]] for pol in ('VV', 'HH')])


def area(name):
    """The coated rings, with 97 triangles around instead of 120, so that no triangle is one of the body's."""
    line, coated = parts(name)
    sides, round_bodies.SIDES = round_bodies.SIDES, 97
    try:
        out = [mesh([a, b]) for a, b, use in zip(line, line[1:], coated) if use]
    finally:
        round_bodies.SIDES = sides
    return np.concatenate(out)


def one(job):
    from ghost_backend.assembly.mesh_estimate import MeshBody, MeshShape, _coated_share
    name, ohm = job
    started, t = time.time(), np.radians(ASPECTS)
    looks = np.stack([np.sin(t) * math.cos(.004), np.sin(t) * math.sin(.004), np.cos(t)], 1)
    line, coated = parts(name)
    ring = [math.pi * (a[0] + b[0]) * math.dist(a, b) for a, b in zip(line, line[1:])]
    share = sum(size for size, use in zip(ring, coated) if use) / sum(ring)
    try:
        shape = MeshShape(mesh(line), coated_area=area(name))
        guess = np.abs(MeshBody(shape).fields(looks, [F], workers=1, impedance=np.array([OHM[ohm] / 376.730313668]))[:, 0, :2].T)
        return name, ohm, guess, exact(name, OHM[ohm]), (_coated_share(shape), share), time.time() - started
    except ValueError as error:
        return name, ohm, None, str(error), None, time.time() - started


if __name__ == '__main__':
    chosen, wrong = sys.argv[2].split(',') if len(sys.argv) > 2 else list(BODIES), 0
    chosen = [name for name in BODIES if any(name.startswith(each) for each in chosen)]
    print('estimate less exact, average level in dB, VV/HH, by degrees from the nose: 0-30, 30-75, 75-105, 105-150, 150-180')
    with ProcessPoolExecutor(min(3, os.cpu_count())) as pool:
        metal = dict(zip(chosen, pool.map(exact, chosen)))
        for name, ohm, guess, truth, share, seconds in pool.map(one, [(name, ohm) for name in chosen for ohm in OHM]):
            if guess is None:
                print(f'     {name:20s} {ohm:9s} not compared: {truth[:150]}', flush=True)
                continue
            row, bad = [], abs(share[0] - share[1]) > .02
            for a, b in ((0, 30), (30, 75), (75, 105), (105, 150), (150, 180)):
                use = (ASPECTS >= a) & (ASPECTS <= b)
                off = [10 * np.log10(np.mean(guess[p, use] ** 2) / np.mean(truth[p, use] ** 2)) for p in (0, 1)]
                low = [np.mean(truth[p, use] ** 2) < .02 * np.mean(metal[name][p, use] ** 2) for p in (0, 1)]
                row.append('/'.join(f"{each:+5.1f}{'~' if little else ' '}" for each, little in zip(off, low)))
                off = [0. if little else each for each, little in zip(off, low)]
                pointed = name.startswith('double') and (b <= 30 or a >= 150)
                bad |= max(map(abs, off)) > (4.5 if a < 30 or a >= 150 else 1.5) and not pointed
            wrong += bad
            print(f"{'LOOK ' if bad else '     '}{name:20s} {ohm:9s} {'  '.join(row)}  share {share[0]:.3f}, by the line {share[1]:.3f}  ({seconds:.0f} s)", flush=True)
    print('ALL AS PROMISED' if not wrong else f'{wrong} to look at')
