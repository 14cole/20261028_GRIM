"""Bodies coated on a part of their skin against GHOST's 2-D solution, with the coated sides drawn by lot.

    part_coated.py CHECKOUT [HOW MANY [SEED [PROCESSES]]]

Long prisms as in ../UPD-053/prisms.py, whose cross-sections have wedges of 20 to 120 degrees and inner corners. For every body some of its
sides are drawn by lot, one of them often only for a part of its width, and get an impedance drawn by lot. The mesh of the coated area has other triangles
than the body: cut into strips and along the other diagonal, drawn from either side, and sometimes a hair off the skin. The 2-D solution
gets the same sides coated. Average levels in dB and likeness of the complex fields. One and a half minutes for 24 bodies on 3 processors.
"""
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'UPD-053'))
import numpy as np
from prisms import F, LOOKS, SHAPES, WAVE, level, prism

OHM = [120 + 150j, 300 + 80j, 377 + 0j, 60 - 200j, 900 + 300j, 40 + 10j, 200 - 60j]


def drawn(number, seed):
    """A body with its coated sides: corners, one flag for each side, and the impedance."""
    rng = np.random.default_rng([seed, number])
    name = list(SHAPES)[number % len(SHAPES)]
    corners = [tuple(map(float, p)) for p in SHAPES[name][0]]
    split = int(rng.integers(len(corners)))
    if rng.random() < .7:                                   # the coating may end on a side
        a, b = np.array(corners[split]), np.array(corners[(split + 1) % len(corners)])
        corners.insert(split + 1, tuple(a + (b - a) * rng.uniform(.25, .75)))
    coated = rng.random(len(corners)) < rng.uniform(.25, .75)
    if not coated.any() or coated.all():
        coated[split] = not coated[split]
    return name, corners, coated, OHM[int(rng.integers(len(OHM)))], rng


def area(corners, coated, length, rng):
    """The coated sides as another mesh: strips cut along the other diagonal, perhaps from inside, perhaps a hair off."""
    out, inside, off = [], rng.random() < .5, rng.choice([0., 0., 2e-5, -2e-5])
    for (a, b), use in zip(zip(corners, corners[1:] + corners[:1]), coated):
        if not use:
            continue
        a, b = np.array(a), np.array(b)
        out_of = np.array([b[1] - a[1], a[0] - b[0]]) / np.linalg.norm(b - a) * off * length
        cuts = np.concatenate([[0.], np.sort(rng.random(int(rng.integers(1, 5)))), [1.]]) * length
        for low, high in zip(cuts, cuts[1:]):
            p, q, r, s = ((*(at + out_of), z) for at, z in ((a, low), (b, low), (b, high), (a, high)))
            out += [(p, q, s), (q, r, s)]
    out = np.array(out) * WAVE
    return out[:, ::-1] if inside else out


def estimate(corners, coated, ohm, rng):
    from ghost_backend.assembly.mesh_estimate import MeshBody, MeshShape
    turn = np.radians(LOOKS)
    looks, fields, right = np.stack([np.cos(turn), np.sin(turn), 0 * turn], 1), [], True
    for length in (12, 6):
        shape = MeshShape(prism(corners, length), coated_area=area(corners, coated, length, rng))
        sides = np.repeat(coated, 2)
        found = shape.coated if hasattr(shape, 'coated') else shape.skin > 0                  # its name before UPD-061
        right &= len(found) >= len(sides) and bool(np.array_equal(found[:len(sides)], sides)) and not found[len(sides):].any()
        fields.append(MeshBody(shape).fields(looks, [F], workers=1, impedance=np.array([ohm / 376.730313668]))[:, 0])
    return ((fields[0] - fields[1]) / (6 * WAVE))[:, [1, 0]].T, right


def exact(corners, coated, ohm):
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    ring = [(x * WAVE, y * WAVE) for x, y in corners]
    sides = [(b, a, use) for a, b, use in zip(ring, ring[1:] + ring[:1], coated)][::-1]         # metal outlines run clockwise
    lines = ['Title: t']
    for number, (a, b, use) in enumerate(sides):
        lines += [f'Segment: s{number}', f'properties: 2 -20 {20 if use else 0} 0 0', f'{a[0]:.15g} {a[1]:.15g} {b[0]:.15g} {b[1]:.15g}']
    text = '\n'.join(lines + ['IBCS_Resistances:', f'20 constant {ohm.real:g} {ohm.imag:g} 0 0', 'Dielectrics:', ''])
    with execution_scope(dict(factorization='dense', assembly_threads=1, blas_threads=1, rhs_compression='off', mesh_strategy='global'), limit_blas=True):
        solved = solve_monostatic_rcs_2d(build_geometry_snapshot(*parse_geometry(text)), [F], list(LOOKS), geometry_units='meters', material_base_dir='.')
    field = np.array([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in solved['co_solved_samples'][pol]] for pol in ('VV', 'HH')])
    return field * [[1], [-1]] / math.sqrt(2 * math.pi * WAVE * 8 * math.pi / WAVE)


def one(job):
    name, corners, coated, ohm, rng = drawn(*job)
    started = time.time()
    try:
        guess, right = estimate(corners, coated, ohm, rng)
    except ValueError as exc:
        return name, corners, coated, ohm, str(exc), None, False, time.time() - started
    return name, corners, coated, ohm, guess, exact(corners, coated, ohm), right, time.time() - started


if __name__ == '__main__':
    count, seed, processes = (int(sys.argv[i]) if len(sys.argv) > i else value for i, value in ((2, 24), (3, 1), (4, 3)))
    with ProcessPoolExecutor(processes) as pool:
        results = list(pool.map(one, [(number, seed) for number in range(count)]))
    wrong, worst = 0, []
    print('error of the average level in dB, E across the axis / along it; in brackets the likeness of the complex fields')
    for name, corners, coated, ohm, guess, truth, right, seconds in results:
        what = f"{name:21s} sides {''.join('#' if use else '.' for use in coated):9s} {ohm.real:4.0f}{ohm.imag:+5.0f}j"
        if truth is None:
            wrong += 1
            print(f'STOPS {what}: {guess}')
            continue
        off = [level(guess[p]) - level(truth[p]) for p in (0, 1)]
        like = [np.vdot(truth[p], guess[p]) / np.sqrt(np.sum(np.abs(truth[p]) ** 2) * np.sum(np.abs(guess[p]) ** 2)) for p in (0, 1)]
        bad = max(map(abs, off)) > 1.5 or not right
        wrong += bad
        worst.append(max(map(abs, off)))
        print(f"{'LOOK ' if bad else '     '}{what}  {off[0]:+5.2f}/{off[1]:+5.2f} [{abs(like[0]):.3f}/{abs(like[1]):.3f} at {np.degrees(np.angle(like[0])):+4.0f}/{np.degrees(np.angle(like[1])):+4.0f}]"
              f"{'' if right else '  WRONG TRIANGLES COATED'}  ({seconds:.0f} s)", flush=True)
    print(f'largest error {max(worst):.2f} dB, middle one {np.median(worst):.2f} dB; ' + ('ALL RIGHT' if not wrong else f'{wrong} to look at'))
