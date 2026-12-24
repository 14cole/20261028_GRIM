"""Layers on metal and dielectric bodies: does a certified run still give a result, how well conditioned is it, and how accurate?

    contacts.py CHECKOUT ... [NAME_PART ...]

The first three bodies come from the second review, the others from the first. Errors relative to the peak, against cubic elements on a mesh
graded here by hand down to 0.1 micrometres, without GHOST's own grading; `apart` is how far quadratic elements on another such mesh are from
them. GHOST's own finest meshes are no reference: on a coated box those of `main` are 1e-4 off. About six minutes on four cores.
"""
import json
import os
import subprocess
import sys
import time

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np

ANGLES = list(np.arange(0., 360., 7.5))
C0 = .299792458
METAL, COATED, DIELECTRIC = '2 -20 0 0 0', '4 -20 0 1 0', '3 -20 0 1 0'


def layer(w, d, t):
    """A layer w x d on a metal slab w x t, flush with its edges."""
    return [(DIELECTRIC, [(0, 0), (0, d), (w, d), (w, 0)]), (COATED, [(0, 0), (w, 0)]), (METAL, [(w, 0), (w, -t), (0, -t), (0, 0)])]


def wedges(n, pitch, height, base, thick):
    outer = [(0, 0), (0, base)]
    for i in range(n):
        outer += [((i + .5) * pitch, base + height), ((i + 1) * pitch, base)]
    w = n * pitch
    return [(DIELECTRIC, outer + [(w, 0)]), (COATED, [(0, 0), (w, 0)]), (METAL, [(w, 0), (w, -thick), (0, -thick), (0, 0)])]


def trailing_edge(chord, tip, front, rear):
    """A metal trapezoid that ends in a wedge of absorber."""
    a, b = chord - tip, rear / 2
    return [(METAL, [(a, -b), (0, -front / 2), (0, front / 2), (a, b)]), (COATED, [(a, b), (a, -b)]), (DIELECTRIC, [(a, b), (chord, 0), (a, -b)])]


def strip(w, t, a, b, d):
    """An absorber strip from a to b, d high, on top of a metal slab w x t."""
    return [(METAL, [(b, 0), (w, 0), (w, -t), (0, -t), (0, 0), (a, 0)]), (COATED, [(a, 0), (b, 0)]), (DIELECTRIC, [(a, 0), (a, d), (b, d), (b, 0)])]


def ring(x, y):
    return [(-x, -y), (-x, y), (x, y), (x, -y), (-x, -y)]


def coated(x, y, d):
    return [(DIELECTRIC, ring(x + d, y + d)), (COATED, ring(x, y))]


def two(w, h):
    return [(DIELECTRIC, [(0, 0), (-w, 0), (-w, h), (0, h)]), ('3 -20 0 2 0', [(0, h), (w, h), (w, 0), (0, 0)]), ('5 -20 0 1 2', [(0, 0), (0, h)])]


FERRITE, IRON, LOSSY, GLASS = '1 12.0 -0.1 8.0 -20.0', '1 11.0 -0.5 2.0 -1.6', '1 5.0 -0.1 5.0 -1.0', '1 4.0 -0.05 1 0'
CASES = {
    'six wedges of 60 mm, mu 5-1j, 3 GHz': (wedges(6, .06, .1, .02, .02), LOSSY, 3.),
    'ferrite layer, 6 mm, 0.5 GHz': (layer(.5 * C0 / .5, .006, .05 * C0 / .5), FERRITE, .5),
    'iron-filled layer, 6 mm, 3 GHz': (layer(.2, .006, .005), IRON, 3.),
    'trailing edge of ferrite, 0.8 GHz': (trailing_edge(.7, .2, .08, .03), FERRITE, .8),
    'trailing edge of lossy absorber, 3 GHz': (trailing_edge(.5, .12, .06, .02), LOSSY, 3.),
    'trailing edge of glass, 4 GHz': (trailing_edge(.5, .12, .06, .02), GLASS, 4.),
    'strip of iron-filled absorber, 3 GHz': (strip(.6, .05, .2, .35, .004), IRON, 3.),
    'metal box in ferrite, 6 mm, 0.5 GHz': (coated(.15, .06, .006), FERRITE, .5),
    'metal box in iron-filled absorber, 4 mm, 3 GHz': (coated(.1, .04, .004), IRON, 3.),
    'metal box in lossy absorber, 10 mm, 3 GHz': (coated(.1, .04, .01), LOSSY, 3.),
    'ferrite box, 0.5 GHz': ([(DIELECTRIC, ring(.06, .03))], FERRITE, .5),
    'ferrite beside glass, 0.5 GHz': (two(.08, .06), FERRITE + '\n2 4.0 -0.05 1 0', .5),
    'lossy absorber beside glass, 3 GHz': (two(.06, .05), LOSSY + '\n2 4.0 -0.05 1 0', 3.),
}
MODES, TRUTH = ('linear pair', 'automatic'), ('p3@10', 'p2@20')


def text(parts, dielectric):
    lines = ['Title: t']
    for i, (properties, points) in enumerate(parts):
        lines += [f'Segment: part{i}', 'properties: ' + properties]
        lines += [' '.join(f'{v:.17g}' for v in (*a, *b)) for a, b in zip(points, points[1:])]
    return '\n'.join(lines + ['IBCS_Resistances:', 'Dielectrics:', dielectric, ''])


def by_hand(parts, dielectric, f, per_wavelength, ratio, smallest=1e-7):
    """The same body with every panel drawn: geometric steps toward both ends of every side."""
    index = {row.split()[0]: abs((complex(*map(float, row.split()[1:3])) * complex(*map(float, row.split()[3:5]))) ** .5) for row in dielectric.split('\n')}
    drawn = []
    for properties, points in parts:
        kind, _, law, *media = properties.split()
        step = C0 / f / max(index.get(m, 1) for m in media) / per_wavelength
        path = []
        for a, b in zip(np.asarray(points[:-1], float), np.asarray(points[1:], float)):
            length, ladder, d = np.linalg.norm(b - a), [0.], smallest
            while d < .4 * length and d * (1 - ratio) < step:
                ladder.append(d)
                d /= ratio
            low, high = ladder[-1], length - ladder[-1]
            count = max(1, int(np.ceil((high - low) / step)))
            path += [tuple(a + (b - a) * t / length) for t in (*ladder, *(low + (high - low) * i / count for i in range(1, count)), *(length - d for d in ladder[:0:-1]))]
        drawn.append((' '.join((kind, '1', law, *media)), path + [tuple(points[-1])]))
    return drawn


def worker():
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
    for name, mode in json.loads(sys.stdin.read()):
        (parts, dielectric, f), one, started = CASES[name], dict(name=name, mode=mode), time.process_time()
        try:
            order, density = (int(mode[1]), int(mode[3:])) if mode in TRUTH else (1, 0)
            drawn = by_hand(parts, dielectric, f, density, .2 if order == 3 else .3) if density else parts
            snapshot = build_geometry_snapshot(*parse_geometry(text(drawn, dielectric)))
            options = dict(factorization='dense', assembly_threads=1, blas_threads=1, rhs_compression='off')
            if mode in MODES:
                with execution_scope(dict(options, mesh_strategy='adaptive' if mode == 'automatic' else 'global'), limit_blas=True):
                    result = solve_monostatic_rcs_2d_certified(snapshot, [f], ANGLES, geometry_units='meters', material_base_dir='.')
            else:
                with execution_scope(dict(options, mesh_strategy='global', basis_order=order, mesh_grading=False, enforce_mesh_density=False), limit_blas=True):
                    result = solve_monostatic_rcs_2d(snapshot, [f], ANGLES, geometry_units='meters', material_base_dir='.', strict_quality_gate=False)
            meta = result['metadata']
            one.update(n=meta['dense_largest_system'], condition=meta.get('condition_est_max'), higher=bool(meta.get('adaptive_mesh', {}).get('used')),
                       fields=[[[r['rcs_amp_real'], r['rcs_amp_imag']] for r in result['co_solved_samples'][pol]] for pol in ('VV', 'HH')])
        except Exception as error:
            one['failed'] = str(error)[:110]
        one['s'] = round(time.process_time() - started, 1)
        print('ONE ' + json.dumps(one), flush=True)


def main():
    trees = [os.path.abspath(t) for t in sys.argv[1:] if os.path.isdir(t)]
    wanted = [t for t in sys.argv[1:] if not os.path.isdir(t)]
    names = [n for n in CASES if not wanted or any(w in n for w in wanted)]
    found, running = {}, []
    for tree, modes in [*((tree, MODES) for tree in trees), (trees[0], TRUTH)]:
        jobs = [(n, m) for n in names for m in modes]
        env = dict(os.environ, PYTHONPATH=os.pathsep.join((tree, os.path.join(tree, 'tools', 'GHOST'))))
        w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker'], env=env, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        w.stdin.write(json.dumps(jobs)), w.stdin.close()
        running.append((tree, w))
    for tree, w in running:
        for one in (json.loads(line[4:]) for line in w.stdout if line.startswith('ONE ')):
            found[tree, one['name'], one['mode']] = one
    for name in names:
        get = lambda tree, mode: np.array(found[tree, name, mode]['fields']) @ [1, 1j]
        true = get(trees[0], TRUTH[0])
        off = lambda field: (np.abs(field - true).max(1) / np.abs(true).max(1))
        print(f'{name}: truth apart {off(get(trees[0], TRUTH[1])).max():.0e}')
        for mode in MODES:
            for tree in trees:
                one = found[tree, name, mode]
                e = None if 'failed' in one else off(get(tree, mode))
                print(f'   {mode:12s} {os.path.basename(tree):11s} ' + (f'NO RESULT: {one["failed"]}' if e is None else
                      f'error VV {e[0]:.1e} HH {e[1]:.1e}, condition {one["condition"]:.1e}, {one["n"]} unknowns, higher order {one["higher"]}') + f', {one["s"]} s')


if __name__ == '__main__':
    worker() if sys.argv[1] == '--worker' else main()
