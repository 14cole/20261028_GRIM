"""Bodies of many shapes and materials with the usual and with the reversed potential: which one is closer to the truth?

    python studies/bounded_regions/shapes.py [--sizes .02 1 3] [--only NAME ...] [--results new.jsonl]

Each body is solved at the frequencies where its width is so many wavelengths. A run is certified as GHOST's window does it
(quadratic elements with a cubic check), but without a limit for the condition number. The truth is a finer cubic mesh,
graded toward every corner as deep as its elements need, also where GHOST itself does not grade because the materials hardly differ. It is
computed with both potentials, and their difference shows how far it can be trusted. Errors are relative to the largest field of the
polarization. Four processes, about seven minutes.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'studies'/'corner_grading')]
C0, ANGLES = .299792458, [0., 20., 65., 90., 140., 205., 250., 310.]
METAL, SKIN, COATED, IBC = '2 -20 0 0 0', '3 -20 0 1 0', '4 -20 0 1 0', '10 constant 75 -20 0 0'
GLASS, LOSSY, WALL = '3.0 -0.03 1 0', '2.8 -0.2 1 0', '4.4 -0.07 1 0'


def box(x, y, cx=0., cy=0.):
    return np.array([(cx-x, cy-y), (cx-x, cy+y), (cx+x, cy+y), (cx+x, cy-y)], float)


def oval(x, y, n=120):
    t = np.pi-2*np.pi*np.arange(n)/n
    return np.column_stack((x*np.cos(t), y*np.sin(t)))


def one(points, material):
    return [(SKIN, points, True)], '', '1 '+material


def coated(outer, inner, material, core=COATED, resistances=''):
    return [(SKIN, outer, True), (core, inner, True)], resistances, '1 '+material


def radome(*inside, resistances='', extra=''):
    """A wall of 10 mm around whatever stands in the air inside."""
    return [(SKIN, box(.5, .4), True), (SKIN, box(.49, .39)[::-1], True), *inside], resistances, '1 '+WALL+extra


TIP = np.array([(-.5, 0.), (.5, .13), (.5, -.13)])
BODIES = {      # about 1 m wide: (parts as (properties, points, closed), impedances, dielectrics)
    # no metal
    'glass block': one(box(.5, .4), GLASS),
    'lossless block, eps 4': one(box(.5, .4), '4 0 1 0'),
    'dense block, eps 10': one(box(.5, .2), '10 -0.1 1 0'),
    'thin glass plate': one(box(.5, .004), GLASS),
    'glass wedge': one(TIP, GLASS),
    'oval, eps 2.2': one(oval(.5, .2), '2.2 -0.001 1 0'),
    'foam block, eps 1.05': one(box(.5, .4), '1.05 0 1 0'),
    'magnetic absorber block': one(box(.5, .3), '4 -0.4 1.5 -0.3'),
    'water, eps 78-10j': one(oval(.5, .3), '78 -10 1 0'),
    'salt water, eps 4-500j': one(oval(.5, .3), '4 -500 1 0'),
    'eps below 1': one(box(.5, .3), '0.5 -0.05 1 0'),
    'glass in glass': ([(SKIN, box(.5, .4), True), ('5 -20 0 1 2', box(.3, .2), True)], '', '1 2.2 -0.01 1 0\n2 6 -0.1 1 0'),
    'glass tube': ([(SKIN, box(.5, .4), True), (SKIN, box(.4, .3)[::-1], True)], '', '1 '+GLASS),
    'two glass blocks, 2 mm apart': ([(SKIN, box(.249, .3, -.25), True), ('3 -20 0 2 0', box(.249, .3, .25), True)], '', '1 '+GLASS+'\n2 6 -0.1 1 0'),
    # with metal
    'radome over a metal box': radome((METAL, box(.2, .1), True)),
    'radome over two metal boxes': radome((METAL, box(.12, .1, -.25), True), (METAL, box(.12, .2, .25), True)),
    'radome over metal and glass': radome((METAL, box(.12, .1, -.25), True), ('3 -20 0 2 0', box(.12, .2, .25), True), extra='\n2 6 -0.1 1 0'),
    'radome over an impedance box': radome(('2 -20 10 0 0', box(.2, .1), True), resistances=IBC),
    'radome full of foam, metal inside': ([(SKIN, box(.5, .4), True), ('5 -20 0 1 2', box(.49, .39), True), ('4 -20 0 2 0', box(.3, .1), True)],
                                          '', '1 '+WALL+'\n2 1.1 -0.001 1 0'),
    'glass block beside a metal box': ([(SKIN, box(.24, .3, -.26), True), (METAL, box(.24, .3, .26), True)], '', '1 '+GLASS),
    'metal, lossless coating': coated(box(.5, .4), box(.46, .36), '4 0 1 0'),
    'metal, coating of three layers': ([(SKIN, box(.5, .4), True), ('5 -20 0 1 2', box(.48, .38), True), ('5 -20 0 2 3', box(.46, .36), True),
                                        ('4 -20 0 3 0', box(.44, .34), True)], '', '1 1.5 -0.2 1 0\n2 2.5 -1 1 0\n3 4 -3 1 0'),
    'impedance body, lossy coating': coated(box(.5, .4), box(.46, .36), LOSSY, '4 -20 10 1 0', IBC),
    # one lossy coating on metal, which has the core potential today
    'metal, thick lossy coating': coated(box(.5, .4), box(.46, .36), LOSSY),
    'metal, thin lossy coating': coated(box(.5, .4), box(.498, .398), '9 -0.4 1.8 -1.6'),
    'metal, ferrite of 1 mm': coated(box(.5, .4), box(.499, .399), '12 -0.5 5 -20'),
    'metal, coating with an open end': ([('2 -20 0 0 0', [(.25, 0), (.5, 0), (.5, -.3), (-.5, -.3), (-.5, 0), (-.25, 0)], False),
                                         (SKIN, [(-.25, 0), (-.25, .05), (.25, .05), (.25, 0)], False), (COATED, [(-.25, 0), (.25, 0)], False)], '', '1 '+LOSSY),
}


def drawing(name):
    from corners import _text
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    return build_geometry_snapshot(*parse_geometry(_text(*BODIES[name])))


def dense_medium(name):
    """Largest refractive index of the body, for the size of its system."""
    index = [abs(np.sqrt(complex(float(a), float(b))*complex(float(c), float(d))))
             for a, b, c, d in (line.split()[1:5] for line in BODIES[name][2].splitlines())]
    return max(index, default=1.)


def worker():
    from campaign import FLAG, amplitudes
    from corners import installed
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.runs.controls import specified_mesh_snapshot
    from ghost_backend.runs.setup import DEFAULT_QUALITY
    from ghost_backend.twod import geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
    threads = dict(assembly_threads=1, blas_threads=1, factorization='dense')
    common = dict(geometry_units='meters', material_base_dir='.')
    relative = lambda a, b: float((abs(a-b).max(1)/abs(b).max(1)).max())
    for name, size in json.loads(sys.stdin.read()):
        row, f, snapshot, fields, truth = dict(name=name, size=size), size*C0, drawing(name), {}, {}
        begun = time.perf_counter()
        for mode in ('standard', 'reversed', 'core'):
            if mode == 'core' and not name.startswith('metal, '):
                continue
            os.environ[FLAG] = mode
            started = time.perf_counter()
            try:
                with execution_scope(dict(threads, mesh_strategy='adaptive'), limit_blas=True):
                    result = solve_monostatic_rcs_2d_certified(snapshot, [f], ANGLES, **common, quality_thresholds=dict(DEFAULT_QUALITY, condition_est_max=1e15))
            except (ValueError, MemoryError) as refused:
                row[mode] = dict(refused=str(refused)[:300])
                continue
            meta, fields[mode] = result['metadata'], amplitudes(result)
            row[mode] = dict(condition=meta['condition_est_max'], gate=meta.get('condition_est_gate_value', meta['condition_est_max']),
                             unknowns=meta['dense_largest_system'], seconds=round(time.perf_counter()-started, 2))
        if 'core' in fields and 'standard' in fields and np.array_equal(fields['core'], fields['standard']):
            del row['core'], fields['core']         # the body has no coating that this potential is for
        if 'standard' in fields and 'reversed' in fields and np.array_equal(fields['standard'], fields['reversed']):
            row['unchanged'] = True
        elif fields:
            fine = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=max(6., 3./size)))
            for mode in ('reversed', 'standard'):
                os.environ[FLAG] = mode
                try:
                    cubic = dict(threads, basis_order=3, mesh_strategy='global', rhs_compression='off')
                    with patch.object(geometry, 'SHARP_GRADING_MAX_EXPONENT', .9999), installed('deep', 3), execution_scope(cubic, limit_blas=True):
                        truth[mode] = amplitudes(solve_monostatic_rcs_2d(fine, [f], ANGLES, **common, strict_quality_gate=False))
                except (ValueError, MemoryError, NotImplementedError) as failed:
                    row['truth failed'] = str(failed)[:200]
            if len(truth) == 2:
                row['truth'] = relative(truth['standard'], truth['reversed'])
            for mode in fields:
                if 'reversed' in truth:
                    row[mode]['error'] = relative(fields[mode], truth['reversed'])
        row['seconds'] = round(time.perf_counter()-begun, 1)
        print('ONE '+json.dumps(row), flush=True)


def summary(rows):
    print('{:36s} {:>5s} {:>7s} | {:>16s} | {:>16s} | {:>16s}'.format('error and condition number', 'size', 'truth', 'usual', 'reversed', 'core'))
    cell = lambda v: '' if v is None else 'refused' if 'refused' in v else '{:.1e} {:.1e}'.format(v.get('error', np.nan), v['gate'])
    for r in rows:
        if not r.get('unchanged'):
            print('{:36s} {:5g} {:>7s} | {:>16s} | {:>16s} | {:>16s}'.format(r['name'], r['size'], '{:.0e}'.format(r['truth']) if 'truth' in r else 'failed',
                  cell(r.get('standard')), cell(r.get('reversed')), cell(r.get('core'))))
    print('the same result with both:', ', '.join(dict.fromkeys(r['name'] for r in rows if r.get('unchanged'))))
    for r in rows:
        for mode in ('standard', 'reversed', 'core'):
            if 'refused' in r.get(mode, {}):
                print('refused:', r['name'], r['size'], mode, r[mode]['refused'][:180])
    both = [(r['standard'], r['reversed'], r) for r in rows if 'error' in r.get('standard', {}) and 'error' in r.get('reversed', {})]
    if both:
        for key, title in (('gate', 'condition number'), ('error', 'error')):
            ratio = np.array([b[key]/a[key] for a, b, _ in both])
            print('{} with both; {}, reversed over usual: median {:.2f}, largest {:.2f}, above 1: {}'.format(
                len(both), title, np.median(ratio), ratio.max(), sum(ratio > 1)))
        print('largest error: usual {:.1e}, reversed {:.1e}'.format(max(a['error'] for a, _, _ in both), max(b['error'] for _, b, _ in both)))
        print('above 1e6: usual {}, reversed {}'.format(sum(a['gate'] > 1e6 for a, _, _ in both), sum(b['gate'] > 1e6 for _, b, _ in both)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--sizes', type=float, nargs='+', default=[.02, 1., 3.]); p.add_argument('--only', nargs='+', default=list(BODIES))
    p.add_argument('--results')
    a = p.parse_args()
    # Dense media only up to the size of a system that four processes can hold.
    jobs = sorted(((n, s) for n in a.only for s in a.sizes if s*dense_medium(n) <= 25), key=lambda j: -j[1]*dense_medium(j[0]))
    env = dict(os.environ, PYTHONPATH=os.pathsep.join((str(ROOT), str(Path(__file__).parent))))
    running, rows = [], []
    for part in range(4):
        w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker'], env=env, text=True,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        w.stdin.write(json.dumps(jobs[part::4])), w.stdin.close()
        running.append(w)

    def collect(w):
        for line in w.stdout:
            if line.startswith('ONE '):
                rows.append(json.loads(line[4:]))
                if a.results:       # kept as they come, so that a stopped run still leaves its results
                    with open(a.results, 'a', newline='\n') as out:
                        out.write(line[4:])
    if a.results:
        open(a.results, 'w').close()
    with ThreadPoolExecutor(4) as threads:
        list(threads.map(collect, running))
    rows.sort(key=lambda r: (list(BODIES).index(r['name']), r['size']))
    summary(rows)


if __name__ == '__main__':
    worker() if sys.argv[1:] == ['--worker'] else main()
