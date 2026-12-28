"""Does a faster PO solver or a faster round-body solver still give the same fields?

    same_fields.py solve CHECKOUT OUT [po] [bor] [round] [large] [ONLY=text]      every case of these kinds, OUT/KIND/CASE.npz with its fields and seconds
    same_fields.py compare OLD NEW                                        the largest difference as a part of the peak, and the seconds

po      bodies with corners, a channel, two ducts, an aircraft, a finned rocket, plates close together, sheets, loose triangles; bare, coated,
        partly coated; no bounce, some, all; both ways of drawing a sheet; the round body solved by GHOST
bor     round bodies with straight tubes, where equal integrals can be used again, and with everything that is nearly a tube and must not be
        taken for one: pieces of unequal length, a radius that changes a little, steps, grooves, a tube in a tube, coats, a dielectric rod,
        a surface impedance. Every body is solved for aspects from end to end
round   meshes in single precision whose round body GHOST solves: tilted, far from the origin, many rings, rings that differ by rounding or
        a little more, a little wider at one end, coated in the middle with a step of any height
large   one case of each solver that takes a minute or more, for the time

No reference is needed: the version before is one, and probe_bor.py and the reviews of UPD-045 and 053 hold the exact ones.
"""
import json
import math
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
C0 = 299792458.0


def compare(old, new):
    import numpy as np
    rows, missing = [], []
    for path in sorted(Path(old).rglob('*.npz')):
        other = Path(new) / path.relative_to(old)
        name = str(path.relative_to(old)).replace('\\', '/')[:-4]
        if not other.exists():
            missing.append(name)
            continue
        with np.load(path) as a, np.load(other) as b:
            if 'error' in a.files or 'error' in b.files:
                texts = [str(z['error']) if 'error' in z.files else 'solved' for z in (a, b)]
                rows.append((0. if texts[0] == texts[1] else np.inf, name, 0., 0., texts))
                continue
            fields = a['field'], b['field']
            seconds = float(a['seconds']), float(b['seconds'])
            texts = [str(z['said']) for z in (a, b)]
            if fields[0].shape != fields[1].shape:
                rows.append((np.inf, name, *seconds, [str(f.shape) for f in fields]))
                continue
            peak = np.abs(fields[0]).max()
            rows.append((float(np.abs(fields[1] - fields[0]).max() / peak), name, *seconds, texts if texts[0] != texts[1] else []))
    for off, name, before, after, texts in sorted(rows, reverse=True):
        print(f'{off:9.1e}  {before:7.1f} s {after:7.1f} s  {name}  {" | ".join(t[:160] for t in texts)}')
    print(f'{len(rows)} cases, {sum(r[0] == 0. for r in rows)} the same bit for bit, the largest difference {max((r[0] for r in rows), default=0.):.1e} of the peak; '
          f'{sum(r[2] for r in rows):.0f} s before, {sum(r[3] for r in rows):.0f} s after' + (f'; missing: {missing}' if missing else ''))


if sys.argv[1] == 'compare':
    compare(*sys.argv[2:4])
    raise SystemExit

TREE, OUT, KINDS = Path(sys.argv[2]).resolve(), Path(sys.argv[3]), [each for each in sys.argv[4:] if '=' not in each] or ['po', 'bor']
ONLY = next((each[5:] for each in sys.argv[4:] if each.startswith('ONLY=')), '')
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path[:0] = [str(TREE), str(TREE / 'tools/GHOST')]
sys.path.append(str(HERE.parent / 'UPD-093'))
import numpy as np

WORK = Path(tempfile.mkdtemp())


def write_stl(name, triangles):
    path = WORK / f'{name}.stl'
    triangles = np.asarray(triangles, '<f4')
    rows = np.zeros(len(triangles), np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
    rows['v'] = triangles
    path.write_bytes(bytes(80) + np.uint32(len(triangles)).tobytes() + rows.tobytes())
    return path


def impedance_file(name, *ohms):
    path = WORK / f'{name}.csv'
    path.write_text('frequency_hz,resistance_ohm,reactance_ohm\n' + ''.join(f'{f:g},{o.real:g},{o.imag:g}\n' for f, o in zip(np.linspace(1e9, 20e9, len(ohms)), ohms)))
    return path


def po_cases():
    from rocket import rocket, spun
    WAVE = C0 / 10e9
    # The bodies of UPD-045 without the solver that this file loads.
    source = (HERE.parent / 'UPD-045' / 'corner_bodies.py').read_text(encoding='utf-8')
    space = dict(np=np, math=math)
    exec(compile(source[source.index('def blocks('):source.index('BODIES["aircraft"][0][0].sort()') + 32], 'corner_bodies.py', 'exec'), space)
    BODIES, blocks = space['BODIES'], space['blocks']

    def turned(points, angles):
        a, b, c = np.radians(angles)
        rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
        rx = np.array([[1, 0, 0], [0, math.cos(c), -math.sin(c)], [0, math.sin(c), math.cos(c)]])
        return points @ (rz @ ry @ rx).T

    bodies = {}
    for name, (lines, filled, _into, position) in BODIES.items():
        bodies[name] = turned(blocks([np.array(line) * WAVE for line in lines], lambda x, y, z, filled=filled: filled(x / WAVE, y / WAVE, z / WAVE)), position)

    def around(profile, sides):
        turn = 2 * np.pi * np.arange(sides) / sides
        ring = np.array([np.column_stack([radius * np.cos(turn), np.full(sides, axis), -radius * np.sin(turn)]) for radius, axis in profile])
        a, b = ring[:-1], ring[1:]
        c, d = np.roll(b, -1, axis=1), np.roll(a, -1, axis=1)
        mesh = np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])
        area = np.linalg.norm(np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]), axis=1)
        return mesh[area > 1e-10 * area.max()]

    r, t, depth = 1.2 * WAVE, .12 * WAVE, 3. * WAVE
    bodies['round duct'] = around([(0, 2.8 * WAVE), (r + t, 2 * WAVE), (r + t, -depth), (r, -depth), (r, 0), (0, 0)], 48)
    ball = np.linspace(0, np.pi, 25)
    bodies['ball'] = around([(1.5 * WAVE * np.sin(a), 1.5 * WAVE * np.cos(a)) for a in ball], 48)
    small = np.concatenate(list(rocket(.4).values())) * .4                           # 1.2 m long, for 6 GHz about 24 wavelengths
    bodies['rocket'] = small
    bodies['rocket, turned'] = spun(small, .3)
    plate = np.array([[(0, 0, 0), (1, 0, 0), (1, 1, 0)], [(0, 0, 0), (1, 1, 0), (0, 1, 0)]], float)
    bodies['two plates close together'] = np.concatenate([plate * 3 * WAVE, (plate * 3 * WAVE + [0, 0, .4 * WAVE])[:, ::-1]])
    bodies['one plate'] = plate * 3 * WAVE
    bodies['one plate, drawn from the other side'] = (plate * 3 * WAVE)[:, ::-1]
    bodies['three plates, a corner'] = np.concatenate([plate * 2.5 * WAVE, (plate[..., [1, 2, 0]] * 2.5 * WAVE), (plate[..., [2, 0, 1]] * 2.5 * WAVE)])
    draw = np.random.default_rng(3)
    middle = draw.uniform(-3, 3, (60, 1, 3))
    bodies['loose triangles'] = (middle + draw.normal(0, .7, (60, 3, 3))) * WAVE
    # far from the origin, and in millimeters: the same body, other numbers
    bodies['step, far away'] = bodies['step'] + [40., -25., 10.]

    coat = impedance_file('coat', 90 + 60j, 300 + 40j, 150 - 80j)
    absorber = impedance_file('absorber', 377 + 0j, 377 + 0j)
    # one frequency at which the body is large and one at which it is small
    for name, mesh in bodies.items():
        size = 6. if name.startswith('rocket') else 10.
        frequencies = [.4 * size, size]
        grid = dict(azimuths_deg=np.arange(0., 360., 30.) if not name.startswith('rocket') else np.arange(0., 360., 45.), elevations_deg=[-50., 0., 12., 80.] if not name.startswith('rocket') else [0., 25.])
        for more, options in (('all bounces', {}), ('no bounce', dict(bounces=1)), ('three', dict(bounces=3)), ('coated', dict(coating=coat)), ('absorber', dict(coating=absorber, bounces=2))):
            if name.startswith('rocket,') and more != 'all bounces':
                continue
            yield f'{name}, {more}', mesh, 'meters', frequencies, grid, options
    yield 'step, normals flipped', bodies['step'], 'meters', [10.], dict(azimuths_deg=np.arange(0., 360., 30.), elevations_deg=[0., 30.]), dict(flip_normals=True)
    yield 'step, in millimeters', bodies['step'] * 1000., 'millimeters', [10.], dict(azimuths_deg=np.arange(0., 360., 30.), elevations_deg=[0., 30.]), {}
    half = bodies['aircraft'][bodies['aircraft'].mean(axis=1)[:, 1] > 0.]
    yield 'aircraft, coated in front', bodies['aircraft'], 'meters', [10.], dict(azimuths_deg=np.arange(0., 360., 30.), elevations_deg=[0., 30.]), dict(coating=coat, coated_area=write_stl('front', half))
    yield 'rocket, its body by GHOST', small, 'meters', [3.], dict(azimuths_deg=np.arange(0., 360., 45.), elevations_deg=[0., 25.]), dict(round_body=True)


def round_cases():
    """Bodies whose round part GHOST solves, as a mesh in single precision has them: tilted, far away, almost straight, stepped, coated."""
    from rocket import rocket, spun
    small = np.concatenate(list(rocket(.4).values())) * .4
    grid = dict(azimuths_deg=np.arange(0., 360., 20.), elevations_deg=[0., 35.])

    def tilted(points, angles=(20., 35., 10.)):
        a, b, c = np.radians(angles)
        turn = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        turn = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]) @ turn
        return points @ (np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]) @ turn).T

    def turned(profile, sides=96):
        turn = 2 * np.pi * (np.arange(sides) + .5) / sides
        ring = np.array([np.column_stack([radius * np.cos(turn), radius * np.sin(turn), np.full(sides, z)]) for radius, z in profile])
        a, b = ring[:-1], ring[1:]
        c, d = np.roll(b, -1, axis=1), np.roll(a, -1, axis=1)
        mesh = np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])
        area = np.linalg.norm(np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]), axis=1)
        return mesh[area > 1e-10 * area.max()]

    nose = [(.05 * math.sin(t), .25 + .1 * math.cos(t)) for t in np.linspace(0, np.pi / 2, 13)]
    nose[0] = (0., .35)
    rings = [(.05, z) for z in np.linspace(.2, -.3, 11)]
    end = [(0., -.3)]
    yield 'rocket', small, 'meters', [3.], grid, dict(round_body=True)
    yield 'rocket, tilted', tilted(small), 'meters', [3.], grid, dict(round_body=True)
    yield 'rocket, tilted, 20 m away', tilted(small) + [20., -8., 5.], 'meters', [3.], grid, dict(round_body=True)
    yield 'rocket, another turn', spun(small, .4), 'meters', [1., 5.], grid, dict(round_body=True)
    yield 'tube with many rings', turned(nose + rings + end), 'meters', [2., 6.], grid, dict(round_body=True)
    yield 'tube with many rings, tilted', tilted(turned(nose + rings + end)), 'meters', [2., 6.], grid, dict(round_body=True)
    draw = np.random.default_rng(7)
    for size in (1e-6, 5e-6, 2e-5, 1e-4):       # the wavelength is 50 mm, and lines are straight within 5e-6 m
        rough = [(r + draw.uniform(-size, size), z) for r, z in rings]
        yield f'rings that differ by {size:g} m', turned(nose + rough + end), 'meters', [6.], grid, dict(round_body=True)
    for size in (2e-6, 1e-5, 1e-4, 1e-3):
        cone = [(r + size * (.2 - z) / .5, z) for r, z in rings]
        yield f'{size:g} m wider at the end', turned(nose + cone + end), 'meters', [6.], grid, dict(round_body=True)
    coat = impedance_file('coat', 90 + 60j, 300 + 40j, 150 - 80j)
    for step in (0., 2e-6, 1e-4, 2e-3):         # a coat in the middle, whose edge is a step this high
        with_coat = [(.05, .2), (.05, .1), (.05 + step, .1), (.05 + step, -.1), (.05, -.1), (.05, -.3)]
        mesh = turned(nose + [p for k, p in enumerate(with_coat) if not k or p != with_coat[k - 1]] + end)
        middle = mesh.mean(axis=1)
        yield f'coated in the middle, a step of {step:g} m', mesh, 'meters', [6.], grid, dict(round_body=True, coating=coat, coated_area=write_stl(f'area{step:g}', mesh[np.abs(middle[:, 2]) < .1000001]))
    # the faces of the steps have a skin of their own
    for step in (2e-6, 1e-4):
        with_coat = [(.05, .2), (.05, .1), (.05 + step, .1), (.05 + step, -.1), (.05, -.1), (.05, -.3)]
        mesh = turned(nose + with_coat + end)
        yield f'only the faces of steps of {step:g} m coated', mesh, 'meters', [6.], grid, dict(
            round_body=True, coating=coat, coated_area=write_stl(f'faces{step:g}', mesh[np.ptp(mesh[..., 2], axis=1) < 1e-9][:-96]))


def po(name, mesh, units, frequencies, grid, options):
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    source = write_stl('mesh', mesh)
    began = time.perf_counter()
    told = estimate_body_from_mesh(str(source), units=units, output_grim=str(WORK / 'body.grim'), frequencies_ghz=list(frequencies), **grid,
                                   **{key: str(value) if isinstance(value, Path) else value for key, value in options.items()})
    seconds = time.perf_counter() - began
    with np.load(told['output'], allow_pickle=False) as z:
        field = next(np.asarray(z[key]) for key in ('rcs_complex', 'rcs_amp', 'rcs') if key in z.files and np.iscomplexobj(z[key]))
    return field, seconds, ' '.join(told['warnings'])


def cut(points, step):
    """Straight lines between the points, cut into pieces of about ``step``."""
    rows = []
    for (r0, z0), (r1, z1) in zip(points, points[1:]):
        n = max(1, round(math.hypot(r1 - r0, z1 - z0) / step))
        rows += [(r0 + (r1 - r0) * i / n, z0 + (z1 - z0) * i / n, r0 + (r1 - r0) * (i + 1) / n, z0 + (z1 - z0) * (i + 1) / n) for i in range(n)]
    return rows


def arc(radius, start, stop, n, z=0.):
    return [(radius * math.sin(a), z + radius * math.cos(a)) for a in np.linspace(start, stop, n + 1)]


def bor_cases():
    """name: (segments, impedances, materials), lengths in meters, from the +z end of the axis to the -z end."""
    a, half, step = .04, .15, .01
    ends = lambda r, h: [(0., h)] + [(r, h), (r, -h)] + [(0., -h)]
    capsule = [(0., half + a)] + arc(a, 0, np.pi / 2, 8, half)[1:] + [(a, -half)] + arc(a, np.pi / 2, np.pi, 8, -half)[1:]
    capsule[-1] = (0., -half - a)
    metal = lambda points: [('skin', '2 0 0 0 0', cut(points, step))]
    found = {
        'flat ends': (metal(ends(a, half)), [], []),
        'capsule': (metal(capsule), [], []),
        'short tube': (metal(ends(a, .012)), [], []),
        'thin wire': (metal(ends(.004, half)), [], []),
        'rocket': (metal([(0., .3), (.02, .22), (.035, .15), (.035, -.1), (.05, -.16), (.05, -.25), (.03, -.27), (0., -.27)]), [], []),
        'steps': (metal([(0., .2), (.03, .2), (.03, .08), (.045, .08), (.045, -.03), (.03, -.03), (.03, -.2), (0., -.2)]), [], []),
        'a groove': (metal([(0., .2), (.04, .2), (.04, .01), (.032, .01), (.032, -.01), (.04, -.01), (.04, -.2), (0., -.2)]), [], []),
        'a cup, a tube in a tube': (metal([(0., .0), (.034, .0), (.034, .2), (.04, .2), (.04, -.1), (0., -.1)]), [], []),
        'a thin gap between two tubes': (metal([(0., .0), (.036, .0), (.036, .2), (.04, .2), (.04, -.1), (0., -.1)]), [], []),
    }
    # pieces of unequal length on one straight tube
    graded = [(a, half * math.cos(t)) for t in np.linspace(0, np.pi, 31)]
    found['unequal pieces'] = ([('skin', '2 0 0 0 0', cut([(0., half), (a, half)], step) + [(*p, *q) for p, q in zip(graded, graded[1:])] + cut([(a, -half), (0., -half)], step))], [], [])
    # a radius that is not quite the same all along: 0.1 micrometer to 1 mm
    for change in (1e-7, 1e-6, 1e-5, 1e-4, 1e-3):
        found[f'almost a tube, {change:g} m wider at one end'] = (metal([(0., half), (a, half), (a + change, -half), (0., -half)]), [], [])
    wavy = [(a + 2e-4 * math.sin(9 * z / half), z) for z in np.linspace(half, -half, 31)]
    found['a wavy tube'] = ([('skin', '2 0 0 0 0', cut([(0., half), wavy[0]], step) + [(*p, *q) for p, q in zip(wavy, wavy[1:])] + cut([wavy[-1], (0., -half)], step))], [], [])
    # coats and dielectrics: both skins of the coat have straight tubes
    outer, inner = ends(a + .004, half + .004), ends(a, half)
    found['coated tube'] = ([('skin', '3 0 0 1 0', cut(outer, step)), ('core', '4 0 0 1 0', cut(inner, step))], [], ['1 3 -.2 1.2 -.1'])
    found['dielectric rod'] = ([('skin', '3 0 0 1 0', cut(ends(.02, half), .006))], [], ['1 2.5 -.02 1 0'])
    found['tube with a surface impedance'] = ([('skin', '2 -20 20 0 0', cut(ends(a, half), step))], ['20 constant 150 60 0 0'], [])
    found['tube with two surface impedances'] = ([('front', '2 -20 20 0 0', cut([(0., half), (a, half), (a, 0.)], step)), ('back', '2 -20 21 0 0', cut([(a, 0.), (a, -half), (0., -half)], step))], ['20 constant 150 60 0 0', '21 constant 40 -30 0 0'], [])
    for name, (segments, impedances, materials) in found.items():
        yield name, segments, impedances, materials, [1.1, 3.4], np.array([0., 7., 33., 60., 85., 90., 101., 140., 180.])


def bor(name, segments, impedances, materials, frequencies, aspects):
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.runs.inputs import load_geometry_snapshot
    lines = [f'Title: {name}']
    for label, properties, rows in segments:
        lines += [f'Segment: {label}', f'properties: {properties}', *(' '.join('%.15g' % v for v in row) for row in rows)]
    path = WORK / 'body.geo'
    path.write_text('\n'.join([*lines, 'IBCS_Resistances:', *impedances, 'Dielectrics:', *materials, '']), encoding='utf-8')
    snapshot, folder = load_geometry_snapshot(str(path), {})
    began = time.perf_counter()
    result = solve_monostatic_rcs_bor(snapshot, list(frequencies), list(aspects), geometry_units='meters', material_base_dir=folder, workers=1)
    seconds = time.perf_counter() - began
    channels = result['co_solved_samples']
    field = np.array([[complex(row['rcs_amp_real'], row['rcs_amp_imag']) for row in channels[pol]] for pol in ('VV', 'HH')]).reshape(2, len(frequencies), -1)
    return field, seconds, ' '.join(str(w) for w in result.get('warnings') or [])


def large_cases():
    from rocket import rocket
    mesh = np.concatenate(list(rocket(1.).values()))
    yield 'po, a rocket 3 m long at 10 GHz', po, (mesh, 'meters', [10.], dict(azimuths_deg=np.arange(0., 181., 5.), elevations_deg=[0., 20.]), {})
    length, a = 1.5, .05
    points = [(0., length), (.02, length - .1), (a, length - .3), (a, 0.), (.04, -.05), (0., -.05)]
    yield 'bor, a rocket 1.5 m long at 5 GHz', bor, ([('skin', '2 0 0 0 0', cut(points, .006))], [], [], [5.], np.arange(0., 181., 5.))


print(f'{TREE.name}: {KINDS}', flush=True)
for kind in KINDS:
    (OUT / kind).mkdir(parents=True, exist_ok=True)
    for case in {'po': po_cases, 'bor': bor_cases, 'round': round_cases, 'large': large_cases}[kind]():
        if ONLY not in case[0]:
            continue
        run, arguments = (case[1], (case[0], *case[2])) if kind == 'large' else (bor if kind == 'bor' else po, case)
        try:
            field, seconds, said = run(*arguments)
            np.savez(OUT / kind / f"{case[0].replace(':', '')}.npz", field=field, seconds=seconds, said=said)
            print(f'{seconds:7.1f} s  {kind}: {case[0]}, {field.shape}, peak {np.abs(field).max():.3g}  {said[:150]}', flush=True)
        except Exception as error:
            np.savez(OUT / kind / f"{case[0].replace(':', '')}.npz", error=f'{type(error).__name__}: {str(error)[:300]}')
            print(f'    no result  {kind}: {case[0]}: {type(error).__name__}: {str(error)[:300]}', flush=True)
            if 'TRACE' in os.environ:
                traceback.print_exc()
