"""The estimate near the nose of round bodies in meshes of irregular triangles, against GHOST's exact solver for round bodies.

    irregular_rims.py CHECKOUT [case=NAME;NAME] [seeds=N] [save=FILE] [before=FILE]

For the finding of 2026-12-28: at the rear rim of a tube the triangles of an irregular mesh lean a little away from the nose, and near the nose
the rim's edges were not counted. The meshes are my own: points on the true skin, shaken, joined by Delaunay in a plane that keeps the angles;
rims are true polygons, flat faces are flat. "regular" is a mesh of rings and quads, in which the tube's triangles lie along the axis.
Levels in dBsm at angles from the nose, and how far the estimate is off. VV has its field in the plane of the look and the axis (the "HH" of a
look at elevation 0). Cases with "whole" go through estimate_body_from_mesh with "Solve the round body with GHOST": a body that is round all over
must then get GHOST's own answer. Cases with "fins" have no exact answer: there the irregular meshes are compared with the regular one.
save and before: keep the numbers, and compare with those of another version; regular meshes should not change. About two minutes on four cores.
"""
import json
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
from scipy.spatial import Delaunay

INCH = .0254
ASPECTS = np.array([0., .1, .25, .5, 1., 1.5, 2., 3., 4., 6., 8., 10., 15., 20., 30.])


def ogive(radius, length, count=60):
    """A pointed ogive that runs smoothly into the tube: (radius, height) from the tip down."""
    big = (radius ** 2 + length ** 2) / (2 * radius)
    down = np.linspace(0, length, count + 1)
    return [(max(math.sqrt(big ** 2 - (length - d) ** 2) + radius - big, 0.) if d else 0., -d) for d in down]


# Outlines in inches from the nose down, and the indices of corners where the skin has a true edge.
BODIES = {
    'rocket': ogive(4, 24) + [(4, -96), (0, -96)],                       # 96 in long, 8 in wide, as in the finding
    'cone and tube': [(0, 0), (4, -24), (4, -96), (0, -96)],
    'boat tail': ogive(4, 24) + [(4, -84), (2.6, -96), (0, -96)],
    'flat front': [(0, 0), (4, 0), (4, -60), (0, -60)],
    'wide': ogive(9, 36) + [(9, -96), (0, -96)],
}


def rings(profile, sides, shaken, seed):
    """Triangles (m). shaken: how far the points inside are moved, as a part of the side of a triangle; 0 with quads is the regular mesh."""
    draw = np.random.default_rng(seed)
    widest = max(r for r, _z in profile)
    side = 2 * math.pi * widest / sides
    # Pieces of the outline between corners; inside a piece the skin is smooth.
    corners = [0]
    for i in range(1, len(profile) - 1):
        (a, b), (c, d), (e, f) = profile[i - 1:i + 2]
        turn = abs(math.atan2(f - d, e - c) - math.atan2(d - b, c - a))
        if math.degrees(turn) > 8:
            corners.append(i)
    corners.append(len(profile) - 1)
    out, joint = [], {}
    for first, last in zip(corners, corners[1:]):
        line = np.array(profile[first:last + 1], float)
        if abs(line[0, 1] - line[-1, 1]) < 1e-9:                          # a flat face square to the axis
            out.append(disk(line, sides, side, shaken, draw))
            continue
        steps = np.hypot(*np.diff(line, axis=0).T)
        along = np.concatenate([[0], np.cumsum(steps)])
        at = lambda s, line=line, along=along: (np.interp(s, along, line[:, 0]), np.interp(s, along, line[:, 1]))
        around = lambda r: max(16, round(2 * math.pi * r / side)) if shaken else sides
        pointed = line[0, 0] == 0
        s, places = .35 * side if pointed else 0., []
        tip = line[0]                                                     # with a fan around it
        while s < along[-1] - .5 * side:
            places.append(s)
            s += .87 * (max(2 * math.pi * float(at(s)[0]) / around(float(at(s)[0])), .25 * side) if shaken and pointed else side)
        places.append(along[-1])
        if len(places) > 2 and not (shaken and pointed):
            places = list(np.linspace(places[0], along[-1], len(places)))
        fine = np.linspace(places[0], along[-1], 4000)
        r, _z = at(fine)
        flat = np.concatenate([[0], np.cumsum(np.diff(fine) * 2 / (r[1:] + r[:-1]))])    # ds / r keeps the angles
        points = []
        for j, s in enumerate(places):
            radius = float(at(s)[0])
            many = around(radius)
            on_rim = j == len(places) - 1 or (j == 0 and not pointed)
            angle = 2 * math.pi * (np.arange(many) + (0 if on_rim or not shaken else draw.random())) / many
            place = np.full(many, s)
            if shaken and not on_rim and j:
                angle = angle + draw.uniform(-shaken, shaken, many) * 2 * math.pi / many
                place = place + draw.uniform(-shaken, shaken, many) * .87 * 2 * math.pi * radius / many
            points.append((angle, place, np.arange(many) + sum(len(p[0]) for p in points)))
        angle, place = (np.concatenate([p[i] for p in points]) for i in (0, 1))
        radius, height = at(place)
        spots = np.stack([radius * np.cos(angle), radius * np.sin(angle), height], 1)
        if not shaken:
            n = sides
            grid = np.arange(len(spots)).reshape(-1, n)
            a, b = grid[:-1], grid[1:]
            c, d = np.roll(b, -1, 1), np.roll(a, -1, 1)
            index = np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3), np.stack([a, c, d], 2).reshape(-1, 3)])
        else:
            turn = np.mod(angle, 2 * math.pi)
            up = np.interp(place, fine, flat)
            flat_spots = np.concatenate([np.stack([turn + 2 * math.pi * k, up], 1) for k in (-1, 0, 1)])
            made = Delaunay(flat_spots).simplices
            middle = flat_spots[made].mean(axis=1)[:, 0]
            made = made[(middle >= 0) & (middle < 2 * math.pi)]
            index = made % len(spots)
            index = index[(index[:, 0] != index[:, 1]) & (index[:, 1] != index[:, 2]) & (index[:, 2] != index[:, 0])]
        out.append(spots[index])
        if line[0, 0] == 0:
            ring = points[0][2][np.argsort(np.mod(angle[points[0][2]], 2 * math.pi))]
            out.append(np.stack([np.repeat([[0., 0., tip[1]]], len(ring), 0), spots[ring], spots[np.roll(ring, -1)]], 1))
    found = np.concatenate(out)
    # All normals out: the outline is star-shaped seen from a line inside it.
    normal = np.cross(found[:, 1] - found[:, 0], found[:, 2] - found[:, 0])
    size = np.linalg.norm(normal, axis=1)
    found, normal, size = found[size > 1e-9 * size.max()], normal[size > 1e-9 * size.max()], size[size > 1e-9 * size.max()]
    middle, low, high = found.mean(axis=1), min(z for _r, z in profile), max(z for _r, z in profile)
    away = middle * [1, 1, 0]
    flat_end = np.abs(normal[:, 2]) > .999999 * size
    away[flat_end] = [0, 0, 1]
    away[flat_end, 2] = np.where(middle[flat_end, 2] > (low + high) / 2, 1, -1)
    turned = np.einsum('ij,ij->i', normal, away) < 0
    found[turned] = found[turned][:, ::-1]
    return found * INCH


def disk(line, sides, side, shaken, draw):
    radius, height = max(line[0, 0], line[-1, 0]), line[0, 1]
    many = max(16, round(2 * math.pi * radius / side)) if shaken else sides
    angle = 2 * math.pi * np.arange(many) / many
    spots = [np.stack([radius * np.cos(angle), radius * np.sin(angle)], 1)]
    for r in np.arange(radius - .87 * side, .4 * side, -.87 * side):
        n = max(5, round(2 * math.pi * r / side))
        angle = 2 * math.pi * (np.arange(n) + draw.random()) / n
        spots.append(np.stack([r * np.cos(angle), r * np.sin(angle)], 1) + (draw.uniform(-shaken, shaken, (n, 2)) * side * .8 if shaken else 0))
    spots = np.concatenate([*spots, [[0., 0.]]])
    made = Delaunay(spots).simplices
    return np.concatenate([spots, np.full((len(spots), 1), height)], 1)[made]


def exact(profile, ghz, ohm):
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.runs.inputs import load_geometry_snapshot
    text = (f'title: b\nsegment: body 2\nproperties: 2 -20 {0 if ohm is None else 20} 0 0\n' + ''.join(
        f'{a[0] * INCH:.12g} {a[1] * INCH:.12g} {b[0] * INCH:.12g} {b[1] * INCH:.12g}\n' for a, b in zip(profile, profile[1:]))
        + 'IBCS_Resistances:\n' + ('' if ohm is None else f'20 constant {ohm.real:g} {ohm.imag:g} 0 0\n') + 'Dielectrics:\n')
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'body.geo'
        path.write_text(text)
        snapshot = load_geometry_snapshot(str(path), {})
    solved = solve_monostatic_rcs_bor(snapshot[0] if isinstance(snapshot, tuple) else snapshot, [ghz], list(ASPECTS), geometry_units='meters')
    return np.abs([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in solved['co_solved_samples'][pol]] for pol in ('VV', 'HH')])


def fins(count=4):
    """Thin plates that go into the tube, with a swept front edge: closed blocks, normals out."""
    line, out = np.array([(3.9, -80.), (10., -88.), (10., -95.), (3.9, -95.)]), []
    for k in range(count):
        turn = 2 * math.pi * k / count
        r, t = np.array([math.cos(turn), math.sin(turn), 0]), np.array([-math.sin(turn), math.cos(turn), 0])
        one, two = (np.array([a * r + side * .125 * t + [0, 0, z] for a, z in line]) for side in (1, -1))
        faces = [one[[0, 1, 2]], one[[0, 2, 3]], two[[0, 1, 2]], two[[0, 2, 3]]]
        for i in range(4):
            j = (i + 1) % 4
            faces += [np.array([one[i], one[j], two[j]]), np.array([one[i], two[j], two[i]])]
        faces, middle = np.array(faces), (one.mean(0) + two.mean(0)) / 2
        away = np.einsum('ij,ij->i', np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]), faces.mean(1) - middle) < 0
        faces[away] = faces[away][:, ::-1]
        out.append(faces)
    return np.concatenate(out) * INCH


def whole(mesh, ghz):
    """The complete step with GHOST's round body, from an STL file: the nose is +y, the looks are at elevation 0."""
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    faces = np.stack([mesh[..., 0], mesh[..., 2], -mesh[..., 1]], -1) / INCH
    normal = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    data = np.zeros(len(faces), [('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    data['n'], data['v'] = normal / np.linalg.norm(normal, axis=1)[:, None], faces
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'body.stl'
        path.write_bytes(bytes(80) + np.uint32(len(faces)).tobytes() + data.tobytes())
        told = estimate_body_from_mesh(str(path), units='inches', output_grim=str(Path(folder) / 'body.grim'), frequencies_ghz=[ghz],
                                       azimuths_deg=list(90 - ASPECTS[::-1]), elevations_deg=[0.], round_body=True)
        grid = RcsGrid.load(told['output'])
        names, field = [str(name) for name in grid.polarizations], np.abs(np.asarray(grid.rcs)[::-1, 0, 0]) / math.sqrt(4 * math.pi)
    return np.stack([field[:, names.index('HH')], field[:, names.index('VV')]]), len(faces)


CASES = {
    'rocket 1.5': ('rocket', 1.5, None, 36), 'rocket 1.5, 72 sides': ('rocket', 1.5, None, 72), 'rocket 0.75': ('rocket', .75, None, 36),
    'rocket 3': ('rocket', 3., None, 72), 'rocket 6': ('rocket', 6., None, 120), 'rocket 1.5, 120+150j': ('rocket', 1.5, 120 + 150j, 36),
    'rocket 3, 60-200j': ('rocket', 3., 60 - 200j, 72), 'cone and tube 1.5': ('cone and tube', 1.5, None, 36), 'cone and tube 3': ('cone and tube', 3., None, 72),
    'boat tail 1.5': ('boat tail', 1.5, None, 36), 'boat tail 3': ('boat tail', 3., None, 72), 'flat front 3': ('flat front', 3., None, 72),
    'wide 1.5': ('wide', 1.5, None, 48), 'wide 3': ('wide', 3., None, 96),
    'rocket 1.5, whole': ('rocket', 1.5, None, 36), 'boat tail 1.5, whole': ('boat tail', 1.5, None, 36),
    'rocket 1, whole': ('rocket', 1., None, 40), 'rocket 3, whole': ('rocket', 3., None, 40),                     # the guide's table, UPD-281
    'cone and tube 1, whole': ('cone and tube', 1., None, 40), 'cone and tube 3, whole': ('cone and tube', 3., None, 40),
    'rocket 1.5, fins': ('rocket', 1.5, None, 36), 'rocket 3, fins': ('rocket', 3., None, 72)}


def one(job):
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    case, seed = job
    name, ghz, ohm, sides = CASES[case]
    if seed < 0:
        return case, seed, exact(BODIES[name], ghz, ohm) if 'fins' not in case else None, 0, 0.
    started = time.time()
    mesh = rings(BODIES[name], sides, .28 if seed else 0., seed)
    if 'whole' in case:
        return case, seed, *whole(mesh, ghz), time.time() - started
    shape = MeshShape(np.concatenate([mesh, fins()]) if 'fins' in case else mesh)
    options = {} if ohm is None else dict(impedance=np.array([ohm / 376.730313668]))
    if ohm is not None:
        from inspect import signature
        assert 'impedance' in signature(MeshBody.fields).parameters
    t, total = np.radians(ASPECTS), 0
    rolls = (.004,) if not seed else (.004, 1.1, 2.3)
    for roll in rolls:                                                    # an irregular mesh is not the same from all sides
        looks = np.stack([np.sin(t) * math.cos(roll), np.sin(t) * math.sin(roll), np.cos(t)], 1)
        total = total + np.abs(MeshBody(shape).fields(looks, [ghz], workers=1, **options)[:, 0, :2].T) ** 2 / len(rolls)
    return case, seed, np.sqrt(total), len(shape.edges), time.time() - started


if __name__ == '__main__':
    words = dict(word.split('=') for word in sys.argv[2:])
    cases = words['case'].split(';') if 'case' in words else list(CASES)
    seeds = range(1, int(words.get('seeds', 2)) + 1)
    level = lambda field: 10 * np.log10(4 * np.pi * np.maximum(field, 1e-9) ** 2)
    found = {}
    with ProcessPoolExecutor(4) as pool:
        for case, seed, field, edges, took in pool.map(one, [(case, seed) for case in cases for seed in (-1, 0, *seeds)]):
            found[case, seed] = None if field is None else level(field), edges
    if 'save' in words:
        Path(words['save']).write_text(json.dumps([[case, seed, got[0].tolist()] for (case, seed), got in found.items() if got[0] is not None]))
    before = {(case, seed): np.array(got) for case, seed, got in json.loads(Path(words['before']).read_text())} if 'before' in words else {}
    near = ASPECTS <= 3
    for case in cases:
        truth = found[case, 0 if 'fins' in case else -1][0]
        print(f"== {case} GHz, {'regular' if 'fins' in case else 'exact'}: " + ' | '.join(f'{pol} ' + ' '.join(f'{x:6.1f}' for x in truth[i]) for i, pol in enumerate(('VV', 'HH'))))
        for seed in (*([] if 'fins' in case else [0]), *seeds):
            got, edges = found[case, seed]
            off = got - truth
            print(f"   {'regular' if not seed else f'mesh {seed}'} ({edges} edges) off by " + ' | '.join(' '.join(f'{x:+6.1f}' for x in off[i]) for i in (0, 1))
                  + f'  0 to 3 deg: {off[0, near].mean():+.1f} / {off[1, near].mean():+.1f}, within 3 dB {np.mean(np.abs(off[:, near]) <= 3) * 100:.0f}%;'
                  f' beyond: {off[0, ~near].mean():+.1f} / {off[1, ~near].mean():+.1f}, {np.mean(np.abs(off[:, ~near]) <= 3) * 100:.0f}%')
            if (case, seed) in before:
                was = before[case, seed] - truth
                print(f'      before: 0 to 3 deg: {was[0, near].mean():+.1f} / {was[1, near].mean():+.1f}, within 3 dB {np.mean(np.abs(was[:, near]) <= 3) * 100:.0f}%;'
                      f' beyond: {was[0, ~near].mean():+.1f} / {was[1, ~near].mean():+.1f}, {np.mean(np.abs(was[:, ~near]) <= 3) * 100:.0f}%; largest change {np.abs(off - was).max():.2f} dB')
    print('angles', *ASPECTS)
