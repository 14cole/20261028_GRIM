"""UPD-083: sides that tie are refined together. Do all solvers now agree on symmetric bodies, is the field symmetric, and is it as right as before?

    symmetric.py CHECKOUT OLD_CHECKOUT [COUNT] [SEED] [PROCESSES] [SCALE]

Bodies drawn by lot, 1 to 5 wavelengths (times SCALE): polygons with one, two or many mirror lines, two equal bodies side by side, ducts, plates, in metal, with an impedance,
of dielectric, coated, as a radome with metal inside, as an open resistive sheet; and as a control bodies without any symmetry. Solved as the app does with
Dense by both checkouts, by the new one also with Compressed, with and without the fast multipole method. The truth: cubic elements on a finer mesh.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / part) for part in ('UPD-032', 'coated_bodies')]
import numpy as np
from contacts import by_hand, text

C0, ANGLES = .299792458, np.arange(0., 360., 5.)
GLASS, LOSSY = '1 3.2 -0.03 1 0', '1 5.0 -0.4 1.5 -0.3'


def closed(points):
    return [tuple(map(float, p)) for p in points] + [tuple(map(float, points[0]))]


def clockwise(points):
    points = np.asarray(points, float)
    area = np.sum(points[:, 0] * np.roll(points[:, 1], -1) - np.roll(points[:, 0], -1) * points[:, 1])
    return points[::-1] if area > 0 else points


def outline(kind, rng, size):
    """A clockwise outline, and its mirror lines: x means that y -> -y changes nothing."""
    if kind == 'many':
        n = int(rng.choice([4, 6, 8, 12, 24, 48])); t = 2 * np.pi * (np.arange(n) + .5) / n
        return clockwise(np.stack([size * np.cos(t), size * np.sin(t)], 1)), 'xy', f'{n} equal sides'
    if kind == 'two lines':
        a, b, c = size, size * rng.uniform(.3, .9), rng.uniform(.3, .8)
        half = [(a, c * b), (c * a, b)] if rng.random() < .6 else [(a, b)]
        corner = half + [(-x, y) for x, y in half[::-1]]
        return clockwise(corner + [(x, -y) for x, y in corner[::-1]]), 'xy', 'two mirror lines'
    if kind == 'one line':
        n = int(rng.integers(2, 5)); x = np.sort(rng.uniform(-size, size, n))[::-1]; y = rng.uniform(.15, .7, n) * size
        upper = list(zip(x, y))
        return clockwise([(size * 1.1, 0.)] * int(rng.random() < .5) + upper + [(a, -b) for a, b in upper[::-1]]), 'x', 'one mirror line'
    if kind == 'duct':
        a, b, w = size, size * rng.uniform(.4, .8), size * rng.uniform(.06, .15)
        return clockwise([(a, b), (-a, b), (-a, -b), (a, -b), (a, -b + w), (-a + w, -b + w), (-a + w, b - w), (a, b - w)]), 'x', 'duct'
    t = np.sort(rng.uniform(0, 2 * np.pi, int(rng.integers(4, 8)))); t = t if np.diff(t, append=t[0] + 2 * np.pi).min() > .5 else 2 * np.pi * (np.arange(5) + rng.uniform(-.2, .2, 5)) / 5
    return clockwise(np.stack([np.cos(t), np.sin(t)], 1) * size * rng.uniform(.6, 1., len(t))[:, None]), '', 'no symmetry'


def bodies(count, seed, scale=1.):
    rng, found = np.random.default_rng(seed), []
    kinds, materials = ['many', 'two lines', 'one line', 'duct', 'none'], ['metal', 'impedance', 'dielectric', 'coated', 'radome', 'sheet', 'two']
    for i in range(count):
        kind, made = kinds[i % 5], materials[int(rng.integers(7)) if i % 5 != 3 else int(rng.choice([0, 1]))]
        size = scale * C0 / 10 * rng.uniform(.6, 2.6 if made in ('metal', 'impedance', 'sheet') else 1.6)
        points, lines, note = outline(kind, rng, size)
        material, scaled = '', lambda by: closed(np.asarray(points) * by)
        if made == 'metal':
            parts = [('2 -20 0 0 0', scaled(1))]
        elif made == 'impedance':
            parts, material = [('2 -20 1 0 0', scaled(1))], 'IBC'
        elif made == 'dielectric':
            parts, material = [('3 -20 0 1 0', scaled(1))], GLASS
        elif made == 'coated':
            parts, material = [('3 -20 0 1 0', scaled(1)), ('4 -20 0 1 0', scaled(.9))], LOSSY
        elif made == 'radome':
            parts, material = [('3 -20 0 1 0', scaled(1)), ('3 -20 0 1 0', scaled(.88)[::-1]), ('2 -20 0 0 0', scaled(.4))], GLASS
        elif made == 'sheet':
            parts, material = [('1 -20 1 0 0', scaled(1)[:-1] if kind == 'none' else scaled(1))], 'IBC'
        else:                                                   # two equal bodies, one above the other
            gap = (np.asarray(points)[:, 1].max() - np.asarray(points)[:, 1].min()) / 2 + size * .3
            low = np.asarray(points)[:, 1].min() + (np.asarray(points)[:, 1].max() - np.asarray(points)[:, 1].min()) / 2
            above, below = np.asarray(points) + [0, gap - low], np.asarray(points) * [1, -1] - [0, gap - low]
            parts, lines = [('2 -20 0 0 0', closed(above)), ('2 -20 0 0 0', closed(below[::-1]))], 'x' if kind != 'none' else 'x'
        found.append(dict(id=i, parts=parts, material=material, lines=lines, f=10., note=f'{note}, {made}, {size / C0 * 10:.1f} waves'))
    return found


def drawing(one):
    if one['material'] == 'IBC':                                 # a surface impedance, or a resistive sheet
        lines = ['Title: t']
        for i, (kind, points) in enumerate(one['parts']):
            lines += [f'Segment: s{i} {kind[0]}', 'properties: ' + kind]
            lines += ['{:.15g} {:.15g} {:.15g} {:.15g}'.format(*a, *b) for a, b in zip(points, points[1:])]
        return '\n'.join(lines + ['IBCS_Resistances:', '1 constant 150.0 60.0 0 0', 'Dielectrics:', ''])
    return text([(k, [tuple(p) for p in points]) for k, points in one['parts']], one['material'])


def certified(one, factorization):
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
    options = dict(factorization=factorization, assembly_threads=1, blas_threads=1, mesh_strategy='adaptive')
    with execution_scope(options, limit_blas=True):
        result = solve_monostatic_rcs_2d_certified(build_geometry_snapshot(*parse_geometry(drawing(one))), [one['f']], ANGLES.tolist(), geometry_units='meters', material_base_dir='.')
    meta = result['metadata']
    steps = meta['adaptive_mesh'].get('steps') or []
    return (np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['co_solved_samples'][p]] for p in ('VV', 'HH')]),
            dict(n=meta['dense_largest_system'], marked=[s.get('marked_primitives') for s in steps], steps=len(steps), used=bool(meta['adaptive_mesh'].get('used'))))


def fine(one):
    """Cubic elements, all sides three times as fine as the app's first mesh and graded toward the corners."""
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    snapshot = build_geometry_snapshot(*parse_geometry(drawing(one)))
    snapshot['_2d_hp_coarsening'], snapshot['_2d_hp_refinements'] = 1.3, {}
    options = dict(factorization='dense', assembly_threads=1, blas_threads=1, mesh_strategy='local', basis_order=3)
    with execution_scope(options, limit_blas=True):
        result = solve_monostatic_rcs_2d(snapshot, [one['f']], ANGLES.tolist(), geometry_units='meters', material_base_dir='.')
    return np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['co_solved_samples'][p]] for p in ('VV', 'HH')]), dict(n=result['metadata'].get('dense_largest_system'))


def worker(what):
    for one in json.loads(sys.stdin.read()):
        begun = time.time()
        try:
            field, said = fine(one) if what == 'truth' else certified(one, 'dense' if what in ('new', 'old') else 'compressed')
        except Exception as refused:
            field, said = None, dict(refused=type(refused).__name__ + ': ' + ' '.join(str(refused).split())[:300])
        said.update(id=one['id'], field=None if field is None else [field.real.tolist(), field.imag.tolist()], s=time.time() - begun)
        print('ONE ' + json.dumps(said), flush=True)


def main():
    new, old = (os.path.abspath(a) for a in sys.argv[1:3])
    count, seed, processes = (int(sys.argv[k]) if len(sys.argv) > k else standard for k, standard in ((3, 50), (4, 31), (5, 4)))
    jobs, begun, found, bad, look = bodies(count, seed, float(sys.argv[6]) if len(sys.argv) > 6 else 1.), time.time(), {}, 0, []
    waiting = [(what, tree, jobs[k::processes]) for what, tree in (('new', new), ('old', old), ('compressed', new), ('fmm', new), ('truth', new)) for k in range(processes)]
    running = []
    while waiting or running:
        while waiting and len(running) < processes:
            what, tree, some = waiting.pop(0)
            env = dict(os.environ, PYTHONPATH=os.pathsep.join((tree, os.path.join(tree, 'tools', 'GHOST'))), GHOST_HMATRIX_MIN_UNKNOWNS='1', GHOST_2D_FMM=str(int(what == 'fmm')), GHOST_2D_FMM_MIN_UNKNOWNS='1')
            w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker', what], env=env, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            w.stdin.write(json.dumps(some)), w.stdin.close(); running.append((w, what))
        w, what = running.pop(0)
        for line in w.stdout:
            if line.startswith('ONE '):
                said = json.loads(line[4:]); found.setdefault(said['id'], {})[what] = said
    field = lambda said: None if not said or said.get('field') is None else np.array(said['field'][0]) + 1j * np.array(said['field'][1])
    apart, uneven, uneven_before, ratios, growth, same = [], [], [], [], [], 0
    for one in jobs:
        all_ = found.get(one['id'], {}); f = {k: field(all_.get(k)) for k in ('new', 'old', 'compressed', 'fmm', 'truth')}
        if f['new'] is None or f['old'] is None:
            if (f['new'] is None) != (f['old'] is None) or not all_.get('new'):
                look.append(f"{one['note']}: before {'refused' if f['old'] is None else 'a result'}, now {all_.get('new', {}).get('refused', 'a result')}")
            else:
                print(f"   {one['note']}: refused by both, {all_['new'].get('refused')}"[:300], flush=True)
            continue
        peak = np.abs(f['new']).max(); worst = 0.
        for k in ('compressed', 'fmm'):
            if f[k] is None:
                look.append(f"{one['note']}: {k} {all_.get(k, {}).get('refused', 'stopped')[:200]}"); continue
            worst = max(worst, np.abs(f[k] - f['new']).max() / peak)
        apart.append(worst)
        turned = lambda g, line: g[:, (-np.arange(len(ANGLES)) if line == 'x' else len(ANGLES) // 2 - np.arange(len(ANGLES))) % len(ANGLES)]
        now, then = (max((np.abs(f[k] - turned(f[k], line)).max() / peak for line in one['lines']), default=0.) for k in ('new', 'old'))
        uneven.append(now); uneven_before.append(then)
        equal = np.array_equal(f['new'], f['old']); same += equal
        line = f"{one['note']}: {all_['old']['n']} unknowns before, {all_['new']['n']} now, marked {all_['old']['marked']} and {all_['new']['marked']}; other solvers {worst:.0e} away, not symmetric by {then:.0e} before, {now:.0e} now"
        if f['truth'] is not None:
            error = {k: (np.abs(f[k] - f['truth']).max(1) / np.abs(f['truth']).max(1)).max() for k in ('new', 'old')}
            line += f"; error {error['old']:.1e} before, {error['new']:.1e} now" + (', the same bit for bit' if equal else '')
            if not equal:
                ratios.append(error['new'] / error['old']); growth.append(all_['new']['n'] / all_['old']['n'])
            if error['new'] > max(1.5 * error['old'], 2e-5) and not equal:
                look.append('error has grown: ' + line)
        elif all_.get('truth'):
            line += f"; no truth: {all_['truth'].get('refused')}"
        if worst > 1e-7:
            look.append('solvers differ: ' + line)
        if now > 1e-7 and all_['new']['marked']:                # a mesh without marked sides is the reference mesh, which this change doesn't touch
            look.append('not symmetric: ' + line)
        print('  ', line, flush=True)
    print(f'{len(jobs)} bodies in {time.time() - begun:.0f} s; {same} the same bit for bit. Other solvers at most {max(apart):.0e} away; fields of symmetric bodies uneven by {max(uneven_before):.0e} at most before, {max(uneven):.0e} now')
    if ratios:
        print(f'where the mesh changed ({len(ratios)}): {np.median(growth):.2f} times the unknowns at the median, {max(growth):.2f} at most; the error is {np.median(ratios):.2f} times that of before at the median, {max(ratios):.2f} at most')
    print('ALL RIGHT' if not look else f'{len(look)} TO LOOK AT' + ''.join('\n   ' + entry for entry in look))


if __name__ == '__main__':
    worker(sys.argv[2]) if sys.argv[1] == '--worker' else main()
