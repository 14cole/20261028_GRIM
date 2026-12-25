"""UPD-071: the fast multipole method (FMM) against GHOST's Dense solver, on bodies that its author didn't pick.

    against_dense.py CHECKOUT [SEED [BODIES_PER_KIND [KIND,KIND]]]

Both solve the same mesh, whatever its size. The bodies are those of `../FMM_direct/other_bodies.py`: gaps, swarms, shells, layers, cavities,
needles, salt water, foam, cards, films, impedances that vary. New here: gaps of 1e-7 to 1e-4 wavelengths, very small and very large
drawings, and bodies that two media and a card share. Reported: fields that differ by more than 1e-9 of the peak, systems that the FMM
handed over, errors of one that the other doesn't have, and bodies on which the FMM takes more than five times as long as Dense.
"""
import collections
import json
import os
import subprocess
import sys
import time
import warnings

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
here = os.path.dirname(os.path.abspath(__file__))
sys.path[1:1] = [os.path.join(here, '..', 'FMM_direct'), os.path.join(here, '..', 'UPD-032')]
import numpy as np
import other_bodies as known
from contacts import C0, METAL
from other_bodies import ANGLES, GLASS, OUTLINE, box, circle

IN_GLASS = '4 -20 0 1 0'


def hair_gap(r, w):
    """Two flat sides that almost touch."""
    t, gap = w * r.uniform(.1, .3), w * 10 ** r.uniform(-7, -4)
    return [(METAL, box(0, 0, w, t)), (METAL if r.random() < .5 else OUTLINE, box(w * r.uniform(-.3, .3), t + gap, w, t))], GLASS


def hair_coating(r, w):
    a, d = w * r.uniform(.3, .8), w * 10 ** r.uniform(-5, -3)
    return [(OUTLINE, box(-d, -d, a + 2 * d, a + 2 * d)), (IN_GLASS, box(0, 0, a, a))], '1 6.0 -1.5 1.4 -0.6'


def card_on_core(r, w):
    a = w * r.uniform(.5, 1.5)
    return [(OUTLINE, box(0, 0, a, a)), ('5 -20 0 1 2', box(.2 * a, .2 * a, .5 * a, .5 * a)), ('1 -20 20 0 0', [(a, a), (a + w * r.uniform(.5, 2), a + w * r.uniform(-1, 1))])], '1 3.0 -0.1 1 0\n2 8.0 -0.3 2.0 -0.4|' + known.law(r)


MORE = hair_gap, hair_coating, card_on_core


def bodies(seed, each):
    found = known.bodies(seed, each)
    for number, shape in enumerate(MORE):
        r = np.random.default_rng([seed, 900 + number])
        for i in range(each):
            f = float(np.round(np.exp(r.uniform(np.log(.5), np.log(10))), 2))
            found[f'{shape.__name__} {i + 1}'] = *shape(r, C0 / f), f
    r = np.random.default_rng([seed, 990])
    for i in range(each):                       # the same body as a chip and as a ship
        size = 10 ** r.uniform(-5, 4)
        parts, laws = known.nested(r, size) if i % 2 else known.close_pair(r, size)
        found[f'any_size {i + 1}'] = parts, laws, C0 / size
    return found


def worker(seed, each):
    root = os.environ['TREE']
    sys.path[:0] = [root, os.path.join(root, 'tools', 'GHOST')]
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    os.environ.update(GHOST_2D_MIRROR_LU='0', GHOST_HMATRIX_MIN_UNKNOWNS='1')
    cases = bodies(seed, each)
    for name, order in json.loads(sys.stdin.read()):
        parts, laws, f = cases[name]
        one = dict(name=name, order=order, handed=[], told=[])
        try:
            snapshot, fields = build_geometry_snapshot(*parse_geometry(known.text(parts, laws))), {}
        except Exception as error:
            print('ONE ' + json.dumps(dict(one, drawing=f'{type(error).__name__}: {error}'[:160])), flush=True)
            continue
        for method in ('dense', 'compressed'):
            options = dict(basis_order=order, mesh_strategy='global', factorization=method, assembly_threads=1, blas_threads=1, rhs_compression='off')
            started = time.process_time()
            with warnings.catch_warnings(record=True) as told:
                warnings.simplefilter('always')
                try:
                    with execution_scope(options, limit_blas=True):
                        solved = solve_monostatic_rcs_2d(snapshot, [f], ANGLES, geometry_units='meters', material_base_dir='.', strict_quality_gate=False, compute_condition_number=True)
                    meta = solved['metadata']
                    fields[method] = np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in solved['co_solved_samples'][pol]] for pol in ('VV', 'HH')])
                    one.update({'n': meta['dense_largest_system'], method + ' gate': meta['quality_gate']['passed'], method + ' condition': meta.get('condition_est_max'), method + ' backend': str(meta['linear_backend'])})
                    if method == 'compressed':
                        used = [e.get('compressed', {}) for e in meta['compressed_factors']]
                        one['operators'] = [u.get('operator', 'tiles') for u in used]
                        one['handed'] = [str(u['fmm_fallback'])[:140] for u in used if u.get('fmm_fallback')]
                except Exception as error:
                    one[method + ' failed'] = f'{type(error).__name__}: {error}'[:200]
            if method == 'compressed':
                one['told'] = sorted({str(w.message)[:200] for w in told if 'GHOST switched' in str(w.message)})
            one[method + ' s'] = round(time.process_time() - started, 2)
        if len(fields) == 2:
            one['off'] = float(max(np.abs(fields['compressed'] - fields['dense']).max(1) / np.abs(fields['dense']).max(1)))
        print('ONE ' + json.dumps(one), flush=True)


def main():
    root, rest = os.path.abspath(sys.argv[1]), sys.argv[2:]
    seed, each = [int(v) for v in rest[:2]] + [1, 2][len(rest[:2]):]
    kinds = rest[2].split(',') if len(rest) > 2 else []
    names = [name for name in bodies(seed, each) if not kinds or name.split(' ')[0].rstrip(':') in kinds]
    jobs = [(name, 1 + (i % 3)) for i, name in enumerate(names)]                # linear, quadratic and cubic elements in turn
    running, found = [], []
    for i in range(4):
        w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker', str(seed), str(each)], text=True,
                             env=dict(os.environ, TREE=root), stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        w.stdin.write(json.dumps(jobs[i::4])), w.stdin.close()
        running.append(w)
    for w in running:
        found += [json.loads(line[4:]) for line in w.stdout if line.startswith('ONE ')]
        w.wait()
    done = [one for one in found if 'off' in one]
    print(f'{len(jobs)} bodies, {len(found)} came back, {len(done)} solved by both; unknowns {min(o["n"] for o in done)} to {max(o["n"] for o in done)}')
    worst = sorted(done, key=lambda one: -one['off'])
    print('largest differences: ' + '; '.join(f'{o["off"]:.1e} {o["name"]} (order {o["order"]}, {o["n"]} unknowns, condition {o["dense condition"]:.0e})' for o in worst[:4]))
    print(f'median difference {np.median([o["off"] for o in done]):.1e}; operators: {dict(collections.Counter(k for o in done for k in o["operators"]))}')
    print('handed over: ' + (str(dict(collections.Counter(h[:120] for one in done for h in one['handed']))) or 'none'))
    slow = [o for o in found if o.get('compressed s', 0) > 5 * o.get('dense s', 0) + 5]
    for o in slow:
        print(f'   SLOW {o["name"]}: {o["compressed s"]:.0f} s in place of {o["dense s"]:.0f} s, {o.get("n")} unknowns')
    for one in found:
        gates = one.get('dense gate'), one.get('compressed gate')
        if one.get('off', 0) > 1e-9 or 'drawing' in one or 'dense failed' in one or 'compressed failed' in one or gates[0] != gates[1]:
            print('   LOOK', {k: v for k, v in one.items() if k not in ('dense s', 'compressed s', 'operators')})
    lost = [name for name, _ in jobs if name not in {one['name'] for one in found}]
    print('no answer at all: ' + ', '.join(lost) if lost else 'every body came back')
    bad = lost or slow or [o for o in found if o.get('off', 0) > 1e-9 or ('compressed failed' in o) != ('dense failed' in o)]
    print('LOOK AGAIN' if bad else 'ALL RIGHT')
    sys.exit(bool(bad))


if __name__ == '__main__':
    worker(int(sys.argv[2]), int(sys.argv[3])) if sys.argv[1] == '--worker' else main()
