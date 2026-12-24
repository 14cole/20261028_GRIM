"""Layers on metal: does a certified run still give a result, with higher-order elements, and how well conditioned is it?

    python studies/corner_grading/layers.py CHECKOUT ... --results new.jsonl

120 bodies: layers, absorber wedges, trailing edges, strips, boxes coated half or all around, of eight materials.
72 are small, 48 three times as large. Each folder of a checkout of this repository is measured with its own
solver, and compared with the first. About one minute per checkout, 4 processes.
"""
import argparse
import collections
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys

C0 = .299792458
ANGLES = [0., 30., 75., 120., 200., 290.]
MATERIALS = {'mu 5-1j': ('1 5 -0.1 5 -1', 2.), 'ferrite': ('1 12 -0.1 8 -20', .5), 'iron': ('1 11 -0.5 2 -1.6', 2.), 'eps 10': ('1 10 -0.1 1 0', 2.),
             'glass': ('1 4 -0.05 1 0', 3.), 'mu 10-3j': ('1 3 -0.05 10 -3', 1.), 'eps 30': ('1 30 -3 1 0', 1.), 'mu 2': ('1 2 0 2 -0.1', 3.)}
METAL, COATED, OUTSIDE = '2 -20 0 0 0', '4 -20 0 1 0', '3 -20 0 1 0'


def _box(x, y):
    return [(-x, -y), (-x, y), (x, y), (x, -y), (-x, -y)]


def _on_slab(w, thick, top):
    """A layer with this outline on a metal slab, flush with its ends."""
    return [(OUTSIDE, top), (COATED, [(0, 0), (w, 0)]), (METAL, [(w, 0), (w, -thick), (0, -thick), (0, 0)])]


def layer(w, d):
    return _on_slab(.4*w, .03*w, [(0, 0), (0, d), (.4*w, d), (.4*w, 0)])


def wedges(w, d):
    top = [(0, 0), (0, .05*w)]
    for i in range(3):
        top += [((i+.5)*.2*w, .3*w), ((i+1)*.2*w, .05*w)]
    return _on_slab(.6*w, .05*w, top+[(.6*w, 0)])


def trailing_edge(w, d):
    a, b = (.6*w, .02*w), (.6*w, -.02*w)
    return [(METAL, [b, (0, -.05*w), (0, .05*w), a]), (COATED, [a, b]), (OUTSIDE, [a, (.8*w, 0), b])]


def strip(w, d):
    a, b = .3*w, .55*w
    return [(METAL, [(b, 0), (.9*w, 0), (.9*w, -.08*w), (0, -.08*w), (0, 0), (a, 0)]), (COATED, [(a, 0), (b, 0)]),
            (OUTSIDE, [(a, 0), (a, d), (b, d), (b, 0)])]


def coated(w, d):
    return [(OUTSIDE, _box(.2*w+d, .08*w+d)), (COATED, _box(.2*w, .08*w))]


def half_coated(w, d):
    x, y = .2*w, .1*w
    return [(METAL, [(x, 0), (x, -y), (-x, -y), (-x, 0)]), (COATED, [(-x, 0), (-x, y), (x, y), (x, 0)]),
            (OUTSIDE, [(-x, 0), (-x-d, 0), (-x-d, y+d), (x+d, y+d), (x+d, 0), (x, 0)])]


def bodies():
    """{name: (parts, material, GHz)}; the lengths are fractions of the free-space wavelength, or three times that."""
    found = {}
    for size in (1, 3):
        for material, (law, f) in MATERIALS.items():
            for shape in (layer, wedges, trailing_edge, strip, coated, half_coated):
                both = size == 1 and shape in (layer, strip, half_coated)
                for thick in (.02, .06) if both else (.02 if shape in (layer, strip, half_coated) else .03,):
                    found['{}, {}, {} thick, size {}'.format(shape.__name__, material, thick, size)] = (shape(C0/f, thick*C0/f), law, f*size)
    return found


def worker():
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
    cases = bodies()
    for name in json.loads(sys.stdin.read()):
        parts, law, f = cases[name]
        lines = ['Title: layers']
        for i, (properties, points) in enumerate(parts):
            lines += ['Segment: part{}'.format(i), 'properties: '+properties]
            lines += [' '.join('{:.17g}'.format(v) for v in (*a, *b)) for a, b in zip(points, points[1:])]
        snapshot, record = build_geometry_snapshot(*parse_geometry('\n'.join(lines+['IBCS_Resistances:', 'Dielectrics:', law, '']))), dict(name=name)
        try:
            with execution_scope(dict(factorization='dense', mesh_strategy='adaptive', assembly_threads=1, blas_threads=1), limit_blas=True):
                meta = solve_monostatic_rcs_2d_certified(snapshot, [f], ANGLES, geometry_units='meters', material_base_dir='.')['metadata']
            record.update(n=meta['dense_largest_system'], condition=meta['condition_est_max'], result='higher order' if meta['adaptive_mesh']['used'] else 'linear')
        except Exception as error:
            record.update(result='none', failed=str(error)[:120])
        print('ONE '+json.dumps(record), flush=True)


def measure(checkout, names, processes):
    ghost = Path(checkout).resolve()/'tools/GHOST'
    env = dict(os.environ, PYTHONPATH=os.pathsep.join((str(ghost), str(ghost.parents[1]))), OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')

    def part(i):
        run = subprocess.run([sys.executable, '-W', 'ignore', str(Path(__file__).resolve()), '--worker'], env=env, text=True, capture_output=True,
                             input=json.dumps(names[i::4*processes]))
        if run.returncode:
            raise RuntimeError(run.stderr[-500:])
        return [json.loads(line[4:]) for line in run.stdout.splitlines() if line.startswith('ONE ')]
    with ThreadPoolExecutor(processes) as pool:
        return {r['name']: r for rows in pool.map(part, range(4*processes)) for r in rows}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('checkouts', nargs='+'); p.add_argument('--labels', nargs='+'); p.add_argument('--processes', type=int, default=4)
    p.add_argument('--results', type=Path)
    a = p.parse_args()
    names, first, rank = list(bodies()), None, ('none', 'linear', 'higher order')
    for checkout, label in zip(a.checkouts, a.labels or [Path(c).resolve().name for c in a.checkouts]):
        found = measure(checkout, names, a.processes)
        first = first or found
        if a.results:
            with a.results.open('a') as out:
                out.writelines(json.dumps(dict(version=label, **found[n]))+'\n' for n in names)
        print(label, dict(collections.Counter(found[n]['result'] for n in names)))
        solved = [n for n in names if 'condition' in found[n] and 'condition' in first[n]]
        print('   highest condition number {:.1e}, {}'.format(*max((found[n]['condition'], n) for n in solved)))
        print('   largest increase {:.0f} times, {}'.format(*max((found[n]['condition']/first[n]['condition'], n) for n in solved)))
        for n in names:
            if rank.index(found[n]['result']) < rank.index(first[n]['result']):
                print('   worse: {}: {} instead of {}'.format(n, found[n]['result'], first[n]['result']))


if __name__ == '__main__':
    worker() if sys.argv[1:] == ['--worker'] else main()
