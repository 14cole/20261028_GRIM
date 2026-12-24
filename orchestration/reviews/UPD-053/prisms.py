"""The estimate of coated bodies from a mesh against GHOST's 2-D solution with the same impedance.

    prisms.py CHECKOUT [SHAPE,SHAPE [PROCESSES]]

A long prism seen square to its axis returns, for every metre of its length, the 2-D field of its cross-section. The difference between two
lengths removes the ends. The cross-sections have wedges of 20 to 120 degrees and, unlike the round bodies of the submission, inner corners,
where the coated skin reflects twice or more. Impedances: absorbing, matched, capacitive, high and nearly metal, and metal itself for
comparison. Fields are compared with their phase: one constant for all bodies turns the 2-D field into the 3-D one.
"""
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
TREE = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(TREE), str(TREE / 'tools/GHOST')]
import numpy as np

F, WAVE = 6., .299792458 / 6
LOOKS = np.arange(0., 360., 3.) + .7
OHM = {'metal': None, '120+150j': 120 + 150j, '300+80j': 300 + 80j, '377': 377 + 0j, '60-200j': 60 - 200j, '900+300j': 900 + 300j, '15+10j': 15 + 10j}


def triangle(tip, side):
    half = math.radians(tip / 2)
    return [(0, 0), (-side * math.cos(half), side * math.sin(half)), (-side * math.cos(half), -side * math.sin(half))]


# Corners in wavelengths, counter-clockwise, and the looks (degrees from +x) that lead into the inner corner.
SHAPES = {
    'wedge of 20 degrees': (triangle(20, 5), None),
    'wedge of 70 degrees': (triangle(70, 3.5), None),
    'box': ([(-1.5, -1), (1.5, -1), (1.5, 1), (-1.5, 1)], None),
    'pentagon': ([(1.8 * math.cos(math.radians(72 * i + 11)), 1.8 * math.sin(math.radians(72 * i + 11))) for i in range(5)], None),
    'step': ([(0, 0), (4, 0), (4, 1.2), (1.4, 1.2), (1.4, 4), (0, 4)], (10, 80)),
    'channel': ([(0, 0), (3.6, 0), (3.6, 2.6), (3, 2.6), (3, .8), (.6, .8), (.6, 2.6), (0, 2.6)], (45, 135)),
    'groove of 60 degrees': ([(-2.4, -1), (2.4, -1), (2.4, 2.6), (1.5, 2.6), (0, 2.6 - 1.5 * math.sqrt(3)), (-1.5, 2.6), (-2.4, 2.6)], (65, 115)),
    'wing on a body': ([(-1, -1), (1, -1), (1, -.15), (3.5, -.15), (3.5, .15), (1, .15), (1, 1), (-1, 1)], (8, 82)),
}


def capped(polygon):
    """Triangles that fill a simple polygon, by cutting off ears."""
    left, out = [np.array(p, float) for p in polygon], []
    cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(left) > 3:
        for i in range(len(left)):
            a, b, c = left[i - 1], left[i], left[(i + 1) % len(left)]
            others = [p for j, p in enumerate(left) if j not in ((i - 1) % len(left), i, (i + 1) % len(left))]
            if cross(a, b, c) > 1e-12 and not any(cross(a, b, p) >= 0 and cross(b, c, p) >= 0 and cross(c, a, p) >= 0 for p in others):
                out.append((a, b, c)); del left[i]
                break
    return out + [tuple(left)]


def prism(polygon, length):
    points, out = [np.array(p, float) for p in polygon], []
    at = lambda p, z: (p[0], p[1], z)
    for a, b in zip(points, points[1:] + points[:1]):
        out += [(at(a, 0), at(b, 0), at(b, length)), (at(a, 0), at(b, length), at(a, length))]
    for a, b, c in capped(polygon):
        out += [(at(a, length), at(b, length), at(c, length)), (at(c, 0), at(b, 0), at(a, 0))]
    return np.array(out) * WAVE


def estimate(polygon, ohm):
    """(E across the axis, E along it) per metre: VV and HH of the 2-D solver."""
    from ghost_backend.assembly.mesh_estimate import MeshBody, MeshShape
    turn = np.radians(LOOKS)
    looks, options = np.stack([np.cos(turn), np.sin(turn), 0 * turn], 1), {} if ohm is None else dict(impedance=np.array([ohm / 376.730313668]))
    long, short = (MeshBody(MeshShape(prism(polygon, n))).fields(looks, [F], workers=1, **options)[:, 0] for n in (12, 6))
    return ((long - short) / (6 * WAVE))[:, [1, 0]].T


def exact(polygon, ohm):
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    ring = [(x * WAVE, y * WAVE) for x, y in polygon[::-1]]         # metal outlines run clockwise
    text = '\n'.join(['Title: t', 'Segment: body', f'properties: 2 -20 {0 if ohm is None else 20} 0 0']
                     + [f'{a[0]:.15g} {a[1]:.15g} {b[0]:.15g} {b[1]:.15g}' for a, b in zip(ring, ring[1:] + ring[:1])]
                     + ['IBCS_Resistances:'] + ([] if ohm is None else [f'20 constant {ohm.real:g} {ohm.imag:g} 0 0']) + ['Dielectrics:', ''])
    with execution_scope(dict(factorization='dense', assembly_threads=1, blas_threads=1, rhs_compression='off', mesh_strategy='global'), limit_blas=True):
        solved = solve_monostatic_rcs_2d(build_geometry_snapshot(*parse_geometry(text)), [F], list(LOOKS), geometry_units='meters', material_base_dir='.')
    field = np.array([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in solved['co_solved_samples'][pol]] for pol in ('VV', 'HH')])
    # A prism returns 4 pi |F|^2 = 2 L^2 / wavelength * (2-D cross-section), and that is |field|^2 / 4k. E along the axis counts the other way.
    return field * [[1], [-1]] / math.sqrt(2 * math.pi * WAVE * 8 * math.pi / WAVE)


def one(job):
    shape, ohm = job
    polygon, _inside = SHAPES[shape]
    started = time.time()
    return shape, ohm, estimate(polygon, OHM[ohm]), exact(polygon, OHM[ohm]), time.time() - started


def level(field):
    return 10 * np.log10(np.mean(np.abs(field) ** 2))


if __name__ == '__main__':
    chosen = sys.argv[2].split(',') if len(sys.argv) > 2 and sys.argv[2] else list(SHAPES)
    with ProcessPoolExecutor(int(sys.argv[3]) if len(sys.argv) > 3 else os.cpu_count()) as pool:
        results = list(pool.map(one, [(shape, ohm) for shape in chosen for ohm in OHM]))
    wrong = 0
    print('error of the average level in dB, E across the axis (VV of the 2-D solver) / along it (HH); in brackets the likeness of the complex fields')
    for shape, ohm, guess, truth, seconds in results:
        inside = SHAPES[shape][1]
        ranges = [('all looks', LOOKS >= 0)] + ([('into the corner', (LOOKS >= inside[0]) & (LOOKS <= inside[1]))] if inside else [])
        parts, bad = [], False
        for label, use in ranges:
            off = [level(guess[p, use]) - level(truth[p, use]) for p in (0, 1)]
            like = [np.vdot(truth[p, use], guess[p, use]) / np.sqrt(np.sum(np.abs(truth[p, use]) ** 2) * np.sum(np.abs(guess[p, use]) ** 2)) for p in (0, 1)]
            bad |= max(map(abs, off)) > 2
            parts.append(f'{label} {off[0]:+5.1f}/{off[1]:+5.1f} [{abs(like[0]):.3f}/{abs(like[1]):.3f} at {np.degrees(np.angle(like[0])):+4.0f}/{np.degrees(np.angle(like[1])):+4.0f} deg]')
        wrong += bad and ohm != 'metal'
        print(f"{'LOOK ' if bad else '     '}{shape:21s} {ohm:9s} {'; '.join(parts)}  ({seconds:.0f} s)", flush=True)
    print('ALL WITHIN 2 dB' if not wrong else f'{wrong} coated cases differ by more than 2 dB')
