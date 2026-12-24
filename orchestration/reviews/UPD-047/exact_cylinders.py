"""Coated metal cylinders beside false resonances of GHOST's usual coating potential, against the exact series.

    exact_cylinders.py CHECKOUT [COUNT [SEED [PROCESSES]]]

The usual potential fails where J_m(ka) + j J_m'(ka) = 0 (a: radius of the metal, k: wavenumber in the coating). Every body gets a lossy
coating at a relative distance of 1e-6 to 1e-1 from such a zero, or, one in four, a random strong absorber. Each is run as the app does
(certified, adaptive mesh, limit 1e6). The truth is Mie's series with 40 digits, complex, in several directions. A result that is given and
wrong is the danger; a refusal is only a nuisance. About eight seconds per body and process. Needs mpmath and scipy.
"""
import json
import os
import subprocess
import sys

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
import mpmath as mp
import numpy as np

C0, RADIUS, ANGLES = .299792458, .05, [0., 35., 110., 260.]
SIDES = 180


def exact(eps, mu, d, f):
    """The sum of the series for VV (field H along the axis) and HH, towards the radar; the same from every direction."""
    with mp.workdps(40):
        k0 = 2 * mp.pi * mp.mpf(f) / mp.mpf(C0)
        k1, a, b = k0 * mp.sqrt(mp.mpc(eps * mu)), mp.mpf(RADIUS), mp.mpf(RADIUS) * (1 + mp.mpf(d))
        out = []
        for medium, hard in ((eps, 1), (mu, 0)):
            total = mp.mpc(0)
            for n in range(int(k0 * b + 12 * (k0 * b) ** (1 / 3) + 12)):
                p, q = mp.bessely(n, k1 * a, hard), mp.besselj(n, k1 * a, hard)
                inside = mp.besselj(n, k1 * b) * p - mp.bessely(n, k1 * b) * q
                ratio = k1 / mp.mpc(medium) * (mp.besselj(n, k1 * b, 1) * p - mp.bessely(n, k1 * b, 1) * q) / inside
                j, dj, h = mp.besselj(n, k0 * b), mp.besselj(n, k0 * b, 1), mp.hankel2(n, k0 * b)
                dh = dj - 1j * mp.bessely(n, k0 * b, 1)
                total += (2 if n else 1) * (-1) ** n * -(k0 * dj - ratio * j) / (k0 * dh - ratio * h)
            out.append(complex(total))
    return np.array(out)


def zeros():
    """ka of the false resonances, m = 0 to 8, by Newton's method."""
    from scipy.special import jv, jvp
    found = []
    for m in range(9):
        for start in (complex(x, y) for x in np.arange(1., 26., .6) for y in (-.4, -1., -1.7, -2.6)):
            z = start
            for _ in range(50):
                z -= (jv(m, z) + 1j * jvp(m, z)) / (jvp(m, z) + 1j * jvp(m, z, 2))
                if not np.isfinite(z) or abs(z) > 60:
                    break
            if np.isfinite(z) and abs(z) < 26 and z.real > 1 and z.imag < -1e-6 and abs(jv(m, z) + 1j * jvp(m, z)) < 1e-10 * max(1., abs(jv(m, z))) \
                    and not any(m == n and abs(z - other) < 1e-6 for n, other in found):
                found.append((m, z))
    return found


def bodies(count, seed):
    rng, known, out = np.random.default_rng(seed), zeros(), []
    while len(out) < count:
        k0a, d = float(rng.choice([1., 1.8, 3.])), float(10 ** rng.uniform(-1.9, -.5))
        if len(out) % 4 == 3:
            eps, mu = complex(rng.uniform(1, 15), -10 ** rng.uniform(-2, 1.3)), complex(rng.uniform(.5, 10), -10 ** rng.uniform(-2, 1.4))
            m, away = -1, None
        else:
            m, z = known[rng.integers(len(known))]
            away = float(10 ** rng.uniform(-6, -1))
            n = z / k0a * (1 + away * np.exp(2j * np.pi * rng.random()))
            share = rng.choice([0., .3, .5, .8, 1.])  # of the index in mu, so that eps = n^(2-2s), mu = n^(2s)
            eps, mu = n ** (2 - 2 * share), n ** (2 * share)
            if not (1 < n.real < 12 and eps.real > 0 and mu.real > 0 and eps.imag <= 0 and mu.imag <= 0):
                continue
        out.append(dict(m=int(m), away=away, k0a=k0a, d=d, material=[eps.real, eps.imag, mu.real, mu.imag]))
    return out


def circle(radius):
    t = -2 * np.pi * np.arange(SIDES + 1) / SIDES
    radius = radius * np.pi / SIDES / np.tan(np.pi / SIDES) * (1 + (np.pi / SIDES) ** 2 / 2)  # same area as the circle
    return [(radius * np.cos(v), radius * np.sin(v)) for v in t]


def worker():
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.runs.setup import DEFAULT_QUALITY
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
    options = dict(factorization='dense', assembly_threads=1, blas_threads=1, rhs_compression='off', mesh_strategy='adaptive')
    for body in json.loads(sys.stdin.read()):
        lines = ['Title: t']
        for kind, radius in (('3 -20 0 1 0', RADIUS * (1 + body['d'])), ('4 -20 0 1 0', RADIUS)):
            points = circle(radius)
            lines += ['Segment: s' + kind[0], 'properties: ' + kind, *(' '.join(f'{v:.17g}' for v in (*a, *b)) for a, b in zip(points, points[1:]))]
        text = '\n'.join(lines + ['IBCS_Resistances:', 'Dielectrics:', '1 ' + ' '.join(f'{v:.17g}' for v in body['material']), ''])
        f = body['k0a'] * C0 / (2 * np.pi * RADIUS)
        try:
            with execution_scope(options, limit_blas=True):
                result = solve_monostatic_rcs_2d_certified(build_geometry_snapshot(*parse_geometry(text)), [f], ANGLES, geometry_units='meters', material_base_dir='.',
                                                           quality_thresholds=dict(DEFAULT_QUALITY))
            field = [[(r['rcs_amp_real'], r['rcs_amp_imag']) for r in result['co_solved_samples'][pol]] for pol in ('VV', 'HH')]
            body.update(field=field, condition=result['metadata']['condition_est_max'], second='core_coating_retry' in result['metadata'])
        except ValueError as refused:
            body['refused'] = ' '.join(str(refused).split())
        eps, mu = complex(*body['material'][:2]), complex(*body['material'][2:])
        true = exact(eps, mu, body['d'], f)
        body['true'] = [[v.real, v.imag] for v in true]
        print('ONE ' + json.dumps(body), flush=True)


def main():
    tree, numbers = os.path.abspath(sys.argv[1]), [int(v) for v in sys.argv[2:]]
    count, seed, processes = (numbers + [48, 1, 4][len(numbers):])
    jobs, env, running = bodies(count, seed), dict(os.environ, PYTHONPATH=os.pathsep.join((tree, os.path.join(tree, 'tools', 'GHOST')))), []
    for part in range(processes):
        w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker'], env=env, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        w.stdin.write(json.dumps(jobs[part::processes])), w.stdin.close()
        running.append(w)
    rows = [json.loads(line[4:]) for w in running for line in w.stdout if line.startswith('ONE ')]
    # GHOST's amplitude is the sum of the series times one constant, its phase included: 4 in size.
    given = [r for r in rows if 'field' in r]
    ratio = [complex(*v) / complex(*t) for r in given for pol, t in zip(r['field'], r['true']) for v in pol]
    constant = complex(np.median(np.real(ratio)), np.median(np.imag(ratio)))
    for r in given:
        field, true = np.array(r['field']) @ [1, 1j], np.array(r['true']) @ [1, 1j] * constant
        r['error'] = float((np.abs(field - true[:, None]).max(1) / np.abs(true)).max())
    print(f'{len(rows)} of {count} bodies, constant {constant:.4f}')
    for r in sorted(rows, key=lambda r: -r.get('error', 9)):
        e, m = complex(*r['material'][:2]), complex(*r['material'][2:])
        where = 'strong absorber       ' if r['away'] is None else f'm={r["m"]}, {r["away"]:.0e} beside it'
        print(f'   {where} | eps {e:.4g} mu {m:.4g}, {r["d"]:.3f} a thick, k0a {r["k0a"]:g} | ' +
              (f'error {r["error"]:.1e}, condition {r["condition"]:.0e}' + (', second solve' if r['second'] else '') if 'error' in r else 'refused: ' + r['refused'][:110]))
    wrong = sum(r['error'] > 5e-3 for r in given)
    second = [r['error'] for r in given if r['second']]
    print(f'{len(given)} results ({len(second)} from the second solve), {len(rows) - len(given)} refused; largest error {max(r["error"] for r in given):.1e}'
          + (f', of the second solve {max(second):.1e}' if second else '') + f'; {wrong} results wrong by more than 0.5 percent')


if __name__ == '__main__':
    worker() if sys.argv[1] == '--worker' else main()
