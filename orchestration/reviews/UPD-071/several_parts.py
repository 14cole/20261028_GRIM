"""UPD-071: scenes with several separate parts, solved with the fast multipole method (FMM).

    several_parts.py CHECKOUT [pairs,large,random] [SEED [SCENES [LARGEST]]]       (default: pairs,large)

pairs   two equal metal cylinders of 1, 2, 4 and 8 wavelengths radius, .7 to 3 radii apart: 60 scenes with Compressed, one thread each
large   two equal glass cylinders of 7,680 unknowns, .9 to 1.3 radii apart, as Automatic solves them on four threads, with the FMM and without it
random  two to six parts drawn by lot: round bodies, boxes, plates and wing sections of .3 to LARGEST wavelengths (4 unless given), metal or glass

GHOST checks every FMM operator against exact coefficients itself. If it is wrong, the hierarchical matrix takes over ("handed over", the time is lost). If
only the solution fails the check, the solve ends with an error ("no result"). Each part takes one to two minutes on four cores.
"""
import json
import os
import subprocess
import sys
import time

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
here = os.path.dirname(os.path.abspath(__file__))
sys.path[1:1] = [os.path.join(here, '..', 'FMM_direct'), os.path.join(here, '..', 'UPD-032')]
import numpy as np
import other_bodies as known
from contacts import C0, METAL
from other_bodies import ANGLES, GLASS, OUTLINE, box, circle

FREQUENCY = 10.
WAVE = C0 / FREQUENCY
GAPS = .7, .8, .85, .9, .95, 1., 1.05, 1.1, 1.15, 1.2, 1.3, 1.4, 1.6, 2., 3.


def wing(x, y, chord, n=60):
    """A symmetric wing section of 12 percent, its nose at the left, closed at the tail."""
    s = .5 * (1 - np.cos(np.linspace(0, np.pi, n)))
    t = .6 * (.2969 * np.sqrt(s) - .126 * s - .3516 * s ** 2 + .2843 * s ** 3 - .1036 * s ** 4)
    upper = np.stack([s, t], 1)
    points = np.concatenate([upper, upper[::-1][1:] * [1, -1]]) * chord + [x, y]
    points[-1] = points[0]
    return points


def two(kind, radius, gap, index=1.):
    """Two equal cylinders, drawn with sides of a quarter wavelength, as long as it is inside them."""
    n = max(48, int(np.ceil(2 * np.pi * radius * index / .25 / 4)) * 4)
    return [(kind, circle(radius * WAVE, i * (2 + gap) * radius * WAVE, 0., n=n)) for i in (0, 1)]


def by_lot(seed, number, largest):
    r, parts, names, x, before = np.random.default_rng([seed, number]), [], [], 0., 0.
    for _ in range(r.integers(2, 7)):
        size = WAVE * np.exp(r.uniform(np.log(.3), np.log(largest)))
        x += min(size, before) * np.exp(r.uniform(np.log(.2), np.log(2.))) if before else 0.
        y, kind = size * r.uniform(-.4, .4), r.choice(['round', 'box', 'plate', 'wing'], p=[.4, .25, .15, .2])
        shape = (circle(size / 2, x + size / 2, y, n=max(24, int(size / WAVE * 24))) if kind == 'round' else box(x, y, size, size * r.uniform(.3, 1.)) if kind == 'box'
                 else box(x, y, size, .05 * WAVE) if kind == 'plate' else wing(x, y, size))
        metal = kind in ('plate', 'wing') or r.random() < .6
        parts.append((METAL if metal else OUTLINE, shape))
        names.append(f'{"metal" if metal else "glass"} {kind} {size / WAVE:.1f}')
        x += size
        before = size
    return parts, ', '.join(names)


def scenes(what, seed, count, largest):
    """[(name, drawing, laws, options)]"""
    if what == 'pairs':
        return [(f'metal, radius {radius} wavelengths, {gap:g} radii apart', two(METAL, radius, gap), GLASS, dict(basis_order=2)) for radius in (1, 2, 4, 8) for gap in GAPS]
    if what == 'large':
        return [(f'glass, radius 2.5 wavelengths, {gap:g} radii apart', two(OUTLINE, 2.5, gap, 3.), '1 9 0 1 0', dict(basis_order=2)) for gap in (.9, 1., 1.1, 1.2, 1.3)]
    return [(names, parts, GLASS, dict(basis_order=1 + number % 3)) for number in range(count) for parts, names in [by_lot(seed, number, largest)]]


def worker(root, what, way, *numbers):
    sys.path[:0] = [root, os.path.join(root, 'tools', 'GHOST')]
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    os.environ['GHOST_2D_FMM'] = way
    if what == 'random':
        os.environ['GHOST_HMATRIX_MIN_UNKNOWNS'] = '1'
    options = dict(factorization='automatic' if what == 'large' else 'compressed', assembly_threads=4 if what == 'large' else 1, blas_threads=1, mesh_strategy='global')
    of_all = scenes(what, int(numbers[0]), int(numbers[1]), float(numbers[2]))
    for i in json.loads(sys.stdin.read()):
        name, parts, laws, more = of_all[i]
        one, started = dict(number=i, name=name), time.perf_counter()
        try:
            with execution_scope(dict(options, **more), limit_blas=True):
                solved = solve_monostatic_rcs_2d(build_geometry_snapshot(*parse_geometry(known.text(parts, laws))), [FREQUENCY], ANGLES, geometry_units='meters', material_base_dir='.', strict_quality_gate=False)
            meta = solved['metadata']
            used = [e.get('compressed', {}) for e in meta.get('compressed_factors', [])]
            one.update(n=meta['dense_largest_system'], used=sorted({u.get('operator', 'tiles') for u in used}) or ['dense'], handed=[str(u['fmm_fallback'])[:125] for u in used if u.get('fmm_fallback')],
                       field=[[(s['rcs_amp_real'], s['rcs_amp_imag']) for s in solved['co_solved_samples'][p]] for p in ('VV', 'HH')])
        except Exception as error:
            one['stopped'] = f'{type(error).__name__}: {error}'[:110]
        print('ONE ' + json.dumps(dict(one, seconds=time.perf_counter() - started)), flush=True)


def run(root, what, way, numbers, picked, workers):
    running, found = [], {}
    for i in range(workers):
        w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker', root, what, way, *map(str, numbers)], text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        w.stdin.write(json.dumps(picked[i::workers])), w.stdin.close()
        running.append(w)
    for w in running:
        found.update((o['number'], o) for o in (json.loads(line[4:]) for line in w.stdout if line.startswith('ONE ')))
        w.wait()
    return found


def main():
    root, rest = os.path.abspath(sys.argv[1]), sys.argv[2:]
    numbers, good = (rest[1:4] + ['1', '60', '4'][len(rest[1:4]):]), True
    for what in (rest[0] if rest else 'pairs,large').split(','):
        everything, started = list(range(len(scenes(what, int(numbers[0]), int(numbers[1]), float(numbers[2]))))), time.time()
        found = run(root, what, '1', numbers, everything, 1 if what == 'large' else 4)
        other = run(root, what, '0', numbers, everything, 1) if what == 'large' else {}
        handed, stopped = [o for o in found.values() if o.get('handed')], [o for o in found.values() if 'stopped' in o]
        good &= not handed and not stopped and len(found) == len(everything)
        for o in sorted(found.values(), key=lambda o: o['number']):
            line = f'{o["name"]}: {o.get("n", "?")} unknowns, {o["seconds"]:.1f} s by {"+".join(o.get("used", ["-"]))}'
            if o['number'] in other and 'field' in o:
                b = other[o['number']]
                x, y = (np.array(f['field']) @ [1, 1j] for f in (o, b))
                line += f', without the FMM {b["seconds"]:.1f} s by {"+".join(b["used"])}, fields {np.abs(x - y).max() / np.abs(y).max():.0e} apart'
            if 'stopped' in o:
                print(f'WRONG {what}: no result: {line}\n         {o["stopped"]}')
            elif o.get('handed'):
                print(f'LOOK  {what}: handed over: {line}\n         {o["handed"][0]}')
            elif what == 'large':
                print(f'right {what}: {line}')
        sizes = [o['n'] for o in found.values() if 'n' in o]
        print(f'{"right" if not handed and not stopped else "LOOK "} {what}: {len(found)} of {len(everything)} scenes, {min(sizes)} to {max(sizes)} unknowns: {len(handed)} handed over, {len(stopped)} without a result, '
              f'{time.time() - started:.0f} s')
    print('ALL RIGHT' if good else 'LOOK AGAIN')
    sys.exit(not good)


if __name__ == '__main__':
    worker(*sys.argv[2:]) if sys.argv[1] == '--worker' else main()
