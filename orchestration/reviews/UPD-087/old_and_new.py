"""UPD-087: does Dense give the same fields without the second solve, on bodies that its author didn't pick?

    old_and_new.py CHECKOUT [SEED [BODIES_PER_KIND [KIND,KIND [worst]]]]

Every body of `../UPD-071/against_dense.py` is solved twice in one program: with the new rule, and with the old one (`SOLUTION_ERROR = 0` gives the old
target of 3e-15). New here: `tiny` bodies, 1e-5 to 1e-1 wavelengths large, where currents cancel and errors of the solution count more in the field.
Bodies with more than about 6,000 unknowns are left out, because their matrices need too much memory for several programs at a time.
With `worst`, the first solution gets an error by lot that the new rule just accepts (95 percent of its target), so that it is measured at its limit.
Only bodies with a condition number below 1.7e5 count there: above it both rules have the same target.
Reported: fields that differ by more than 1e-9 of the peak, another verdict of the quality gate, the largest relative residual (limit 1e-6).
"""
import json
import os
import subprocess
import sys
import time
import warnings

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
here = os.path.dirname(os.path.abspath(__file__))
sys.path[1:1] = [os.path.join(here, '..', 'UPD-071'), os.path.join(here, '..', 'FMM_direct'), os.path.join(here, '..', 'UPD-032')]
import numpy as np
import against_dense
import other_bodies as known
from contacts import C0
from other_bodies import ANGLES


def bodies(seed, each):
    found = against_dense.bodies(seed, each)
    r = np.random.default_rng([seed, 87])
    for i in range(3 * each):
        size, shape = 10 ** r.uniform(-5, -1), (known.nested, known.close_pair, known.nested)[i % 3]
        parts, laws = shape(r, 1.)
        found[f'tiny {i + 1}'] = parts, laws, C0 * size
    return found


def worker(seed, each, worst):
    root = os.environ['TREE']
    sys.path[:0] = [root, os.path.join(root, 'tools', 'GHOST')]
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.linalg import dense
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    new, own_solve, rng = dense.SOLUTION_ERROR, dense.DenseFactor._solve_columns, np.random.default_rng(seed)
    state = dict(wrong=False, solves=0, first=0, put=[], error=0.)

    def solve(self, b, vector):
        """Count the solves, and put the error by lot into the first solution if asked."""
        inverse, calls = self._apply_inverse, []

        def counted(rhs, **more):
            result = inverse(rhs, **more)
            state['solves'] += 1; calls.append(1); state['first'] += len(calls) == 1
            if len(calls) > 1 or not state['wrong'] or not more.get('return_residual') or self.lu is None:
                return result
            x, _residual = result
            error = rng.normal(size=b.shape) + 1j * rng.normal(size=b.shape)
            residual = self.a @ x - b
            for _ in range(3):                                          # so large that the rule just accepts it
                _physical, scaled = self.backward_errors_by_column(x, b, error)
                error *= .95 * self._refinement_target() / scaled
            changed = x + inverse(error)
            _physical, scaled = self.backward_errors_by_column(changed, b, self.a @ changed - b)
            state['put'].append(float(scaled.max()) / self._refinement_target())
            return changed, None
        self._apply_inverse = counted
        try:
            result = own_solve(self, b, vector)
            state['error'] = max(state['error'], self.event['max_equilibrated_backward_error'])
            return result
        finally:
            del self._apply_inverse
    dense.DenseFactor._solve_columns = solve
    cases = bodies(seed, each)
    for name, order in json.loads(sys.stdin.read()):
        parts, laws, f = cases[name]
        one, fields = dict(name=name, order=order), {}
        try:
            snapshot = build_geometry_snapshot(*parse_geometry(known.text(parts, laws)))
        except Exception as error:
            print('ONE ' + json.dumps(dict(one, drawing=f'{type(error).__name__}: {error}'[:160])), flush=True)
            continue
        for rule in ('old', 'new'):
            dense.SOLUTION_ERROR = 0. if rule == 'old' else new
            state.update(wrong=worst and rule == 'new', solves=0, first=0, put=[], error=0.)
            options = dict(basis_order=order, mesh_strategy='global', factorization='dense', assembly_threads=1, blas_threads=1, rhs_compression='off')
            started = time.process_time()
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                try:
                    with execution_scope(options, limit_blas=True):
                        solved = solve_monostatic_rcs_2d(snapshot, [f], ANGLES, geometry_units='meters', material_base_dir='.', strict_quality_gate=False, compute_condition_number=True,
                                                          max_panels=4000 // (order + 1))
                    meta = solved['metadata']
                    fields[rule] = np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in solved['co_solved_samples'][pol]] for pol in ('VV', 'HH')])
                    one.update({'n': meta['dense_largest_system'], 'condition': meta.get('condition_est_max'), rule + ' gate': meta['quality_gate']['passed'],
                                rule + ' residual': meta.get('residual_norm_max'), rule + ' error': state['error']})
                except Exception as error:
                    one[rule + ' failed'] = f'{type(error).__name__}: {error}'[:200]
            one.update({rule + ' second': state['solves'] - state['first'], rule + ' s': round(time.process_time() - started, 2)})
            if state['put']:
                one['put'] = max(state['put'])
        if len(fields) == 2:
            peak = np.abs(fields['old']).max(1)
            one['off'] = float(max(np.abs(fields['new'] - fields['old']).max(1) / peak))
        print('ONE ' + json.dumps(one), flush=True)


def main():
    root, rest = os.path.abspath(sys.argv[1]), sys.argv[2:]
    worst = 'worst' in rest
    rest = [v for v in rest if v != 'worst']
    seed, each = [int(v) for v in rest[:2]] + [1, 1][len(rest[:2]):]
    kinds = rest[2].split(',') if len(rest) > 2 else []
    names = [name for name in bodies(seed, each) if not kinds or name.split(' ')[0].rstrip(':') in kinds]
    jobs = [(name, 1 + (i % 3)) for i, name in enumerate(names)]                # linear, quadratic and cubic elements in turn
    running, found = [], []
    count = int(os.environ.get('CHECKED_PROCESSES', '4'))
    for i in range(count):
        w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker', str(seed), str(each), str(int(worst))], text=True,
                             env=dict(os.environ, TREE=root), stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        w.stdin.write(json.dumps(jobs[i::count])), w.stdin.close()
        running.append(w)
    for w in running:
        found += [json.loads(line[4:]) for line in w.stdout if line.startswith('ONE ')]
        w.wait()
    large = [one['name'] for one in found if 'panel limit' in one.get('old failed', '') and 'panel limit' in one.get('new failed', '')]
    found = [one for one in found if one['name'] not in large]
    jobs = [job for job in jobs if job[0] not in large]
    print(f'{len(large)} bodies left out as too large')
    done = [one for one in found if 'off' in one]
    if not done:
        print('LOOK AGAIN: no body was solved by both', found[:3])
        sys.exit(1)
    print(f'{len(jobs)} bodies, {len(found)} came back, {len(done)} solved with both rules; unknowns {min(o["n"] for o in done)} to {max(o["n"] for o in done)}, '
          f'condition numbers {min(o["condition"] for o in done):.0e} to {max(o["condition"] for o in done):.0e}')
    fewer = [o for o in done if o['new second'] < o['old second']]
    print(f'second solves: {sum(o["old second"] for o in done)} with the old rule, {sum(o["new second"] for o in done)} with the new one; {len(fewer)} bodies have fewer')
    if worst:
        print(f'errors put into the first solution: {min(o.get("put", 0) for o in done):.2f} to {max(o.get("put", 0) for o in done):.2f} of what is accepted')
    tell = lambda o: f'{o["off"]:.1e} {o["name"]} (order {o["order"]}, {o["n"]} unknowns, condition {o["condition"]:.0e}, backward error {o["old error"]:.0e} and {o["new error"]:.0e})'
    print('largest differences: ' + '; '.join(map(tell, sorted(done, key=lambda o: -o['off'])[:5])))
    print(f'median difference {np.median([o["off"] for o in done]):.1e}; largest relative residual {max(o["old residual"] for o in done):.1e} with the old rule, '
          f'{max(o["new residual"] for o in done):.1e} with the new one')
    if worst:
        same = [one for one in done if one['condition'] >= 1e-9 / 6e-15]
        print(f'{len(same)} bodies with the same target in both rules, off by at most {max((o["off"] for o in same), default=0):.1e} at that limit; '
              f'the others by at most {max(o["off"] for o in done if o not in same):.1e}')
        for one in same:
            one['off'] = 0.
    for one in found:
        if one.get('off', 0) > 1e-9 or 'drawing' in one or 'old failed' in one or 'new failed' in one or one.get('old gate') != one.get('new gate'):
            print('   LOOK', one)
    lost = [name for name, _ in jobs if name not in {one['name'] for one in found}]
    print('no answer at all: ' + ', '.join(lost) if lost else 'every body came back')
    bad = lost or [o for o in found if o.get('off', 0) > 1e-9 or ('old failed' in o) != ('new failed' in o) or o.get('old gate') != o.get('new gate')]
    print('LOOK AGAIN' if bad else 'ALL RIGHT')
    sys.exit(bool(bad))


if __name__ == '__main__':
    worker(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4] == '1') if sys.argv[1] == '--worker' else main()
