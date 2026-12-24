"""Coated metal cylinders beside false resonances of GHOST's usual coating potential: which results pass the condition limit?

    python studies/coated_bodies/resonances.py CHECKOUT [--count 57] [--seed 11] [--results new.jsonl]

The usual potential has a false resonance where J_m(ka) + i J_m'(ka) = 0 (a: radius of the metal, k: wavenumber in the
lossy coating). Each body gets a material at a relative distance of 3e-6 to 3e-2 from such a zero. Each is solved as the
app does with linear panels (two meshes compared, limit 1e6), and once more without a limit, with the usual potential and the
balanced condition estimate. The truth is the same 180-gon with cubic elements and the `core` potential, which has no such
resonance. Four processes, about eight seconds per body and process.
"""
import argparse
import json
import os
import subprocess
import sys

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
import numpy as np

C0, RADIUS, SIDES, ANGLES = .299792458, .05, 180, [0., 40., 95., 200.]
FLAG = 'GHOST_2D_COATING_POTENTIAL'


def zeros():
    """[(m, ka)] for m = 0 to 6 and Re(ka) from 1 to 21, by Newton's method from a grid."""
    from scipy.special import jv, jvp
    found = []
    for m in range(7):
        for x in np.arange(1., 21., .5):
            for y in (-.5, -1.2, -2.2):
                z = complex(x, y)
                for _ in range(40):
                    z -= (jv(m, z) + 1j*jvp(m, z))/(jvp(m, z) + 1j*jvp(m, z, 2))
                    if not np.isfinite(z) or abs(z) > 60:
                        break
                if (np.isfinite(z) and abs(jv(m, z) + 1j*jvp(m, z)) < 1e-10*max(1, abs(jv(m, z))) and 1 < z.real < 21
                        and z.imag < -1e-6 and not any(m == a and abs(z-b) < 1e-6 for a, b in found)):
                    found.append((m, z))
    return found


def bodies(seed, count):
    rng, known, found = np.random.default_rng(seed), zeros(), []
    while len(found) < count:
        m, z = known[rng.integers(len(known))]
        k0a = float(rng.choice([1.5, 2.5]))
        if not 1.3 <= (z/k0a).real <= 9:
            continue
        kind, thick = ('dielectric', 'both', 'magnetic')[rng.integers(3)], float(rng.choice([.02, .08, .3]))
        distance = 10**rng.uniform(-5.5, -1.5)*np.exp(2j*np.pi*rng.random())
        n = z/k0a*(1+distance)
        eps, mu = (complex(v) for v in dict(dielectric=(n*n, 1), both=(n, n), magnetic=(1, n*n))[kind])
        if max(eps.imag, mu.imag) > 0 or min(eps.real, mu.real) <= 0:
            continue
        found.append(dict(m=int(m), k0a=k0a, thick=thick, kind=kind, distance=abs(distance), material=[eps.real, eps.imag, mu.real, mu.imag]))
    return found


def worker():
    from unittest.mock import patch
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.runs.setup import DEFAULT_QUALITY
    from ghost_backend.twod.formulations import combined_regions
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
    options = dict(factorization='dense', assembly_threads=1, blas_threads=1, rhs_compression='off', mesh_strategy='global')
    angle = -2*np.pi*np.arange(SIDES+1)/SIDES

    def drawing(body, density):
        lines = ['Title: coated cylinder']
        for kind, radius in ((3, RADIUS*(1+body['thick'])), (4, RADIUS)):
            points = [(radius*np.cos(v), radius*np.sin(v)) for v in angle]
            lines += [f'Segment: s{kind}', f'properties: {kind} -{density} 0 1 0']
            lines += [' '.join(f'{v:.17g}' for v in (*a, *b)) for a, b in zip(points, points[1:])]
        law = '1 ' + ' '.join(f'{v:.17g}' for v in body['material'])
        return build_geometry_snapshot(*parse_geometry('\n'.join(lines + ['IBCS_Resistances:', 'Dielectrics:', law, ''])))

    def field(result):
        return np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['co_solved_samples'][p]] for p in ('VV', 'HH')])

    def balanced(layout):
        return np.asarray(sorted(offset for offset, _ in layout['dof_map'].values()), int)

    for body in json.loads(sys.stdin.read()):
        f = body['k0a']*C0/(2*np.pi*RADIUS)
        common = dict(geometry_units='meters', material_base_dir='.')

        def app(mode, limit):
            os.environ[FLAG] = mode
            with execution_scope(options, limit_blas=True):
                result = solve_monostatic_rcs_2d_certified(drawing(body, 20), [f], ANGLES, **common,
                                                           quality_thresholds=dict(DEFAULT_QUALITY, condition_est_max=limit))
            error = float((abs(field(result)-true).max(1)/abs(true).max(1)).max())
            return error, result['metadata']['condition_est_max'], 'core_coating_retry' in result['metadata']
        os.environ[FLAG] = 'core'
        with execution_scope(dict(options, basis_order=3), limit_blas=True):
            true = field(solve_monostatic_rcs_2d(drawing(body, 8), [f], ANGLES, **common, strict_quality_gate=False))
        body['usual_error'] = app('core', 1e15)[0]
        try:
            body['error'], body['condition'], body['second_solve'] = app('', 1e6)
        except ValueError as refused:
            body['refused'] = str(refused)[:160]
        with patch.object(combined_regions, 'condition_balance_blocks', balanced):
            body['balanced_error'], body['balanced_condition'], _ = app('standard', 1e15)
        print('ONE ' + json.dumps(body), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('checkout'); p.add_argument('--count', type=int, default=57); p.add_argument('--seed', type=int, default=11)
    p.add_argument('--results')
    a = p.parse_args()
    tree, jobs, running, rows = os.path.abspath(a.checkout), bodies(a.seed, a.count), [], []
    env = dict(os.environ, PYTHONPATH=os.pathsep.join((os.path.join(tree, 'tools', 'GHOST'), tree)))
    for part in range(4):
        w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker'], env=env, text=True,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        w.stdin.write(json.dumps(jobs[part::4])), w.stdin.close()
        running.append(w)
    for w in running:
        rows += [json.loads(line[4:]) for line in w.stdout if line.startswith('ONE ')]
    if a.results:
        with open(a.results, 'w', newline='\n') as out:
            out.writelines(json.dumps(row) + '\n' for row in sorted(rows, key=lambda row: row['distance']))
    summary(rows)


def summary(rows):
    first = [r for r in rows if 'error' in r and not r['second_solve']]
    second = [r for r in rows if r.get('second_solve')]
    plain = [r for r in rows if r['balanced_condition'] < 1e6]
    print(f'{len(rows)} bodies')
    for name, some, key in (('result at once', first, 'error'), ('result of the second solve', second, 'error'),
                            ('usual potential, balanced estimate below 1e6', plain, 'balanced_error')):
        if some:
            print(f'{name}: {len(some)}, largest error {max(r[key] for r in some):.1e} of the peak, '
                  f'{sum(r[key] > 1e-3 for r in some)} above 1e-3')
    print('refused:', sum('refused' in r for r in rows))


if __name__ == '__main__':
    worker() if sys.argv[1:] == ['--worker'] else main()
