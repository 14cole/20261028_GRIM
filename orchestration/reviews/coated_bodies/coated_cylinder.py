"""Round metal cylinders with a coating have an exact solution. Which runs does GHOST refuse for their condition number, and are they wrong?

    coated_cylinder.py CHECKOUT ...

Monostatic RCS per length, one direction. The circle is drawn with 720 sides whose mean radius is right. `error` compares the complex sums'
sizes in dB. "refused" is what the app does: a condition number above 1e6 gives no result. Needs mpmath for the exact series.
"""
import json
import os
import subprocess
import sys

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import mpmath as mp
import numpy as np

C0 = .299792458
MATERIALS = {'iron-filled': (11 - .5j, 2 - 1.6j), 'ferrite': (12 - .1j, 8 - 20j), 'lossy magnetic': (5 - .1j, 5 - 1j), 'magnetic absorber': (9 - .4j, 1.8 - 1.6j),
             'glass': (4 - .05j, 1), 'lossy foam': (1.6 - .9j, 1)}
CASES = [(m, d, f) for m in MATERIALS for d in (.001, .004) for f in ((.5, 1., 2.) if m == 'ferrite' else (2., 4., 8.))]
RADIUS = .05


def exact(eps, mu, d, f):
    """sigma in metres, VV (magnetic field along the axis) and HH, seen from the direction of the wave. 40 digits: with strong losses the
    terms of the layer nearly cancel."""
    with mp.workdps(40):
        k0 = 2 * mp.pi * mp.mpf(f) / mp.mpf(C0)
        k1, a, b = k0 * mp.sqrt(mp.mpc(eps * mu)), mp.mpf(RADIUS), mp.mpf(RADIUS) + mp.mpf(d)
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
            out.append(float(4 / k0 * abs(total) ** 2))
    return out


def circle(radius, sides=720):
    t = -2 * np.pi * np.arange(sides + 1) / sides
    radius = radius * np.pi / sides / np.tan(np.pi / sides) * (1 + (np.pi / sides) ** 2 / 2)  # the area of the drawing is the area of the circle
    return [(radius * np.cos(v), radius * np.sin(v)) for v in t]


def worker():
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    for name, d, f in json.loads(sys.stdin.read()):
        eps, mu = (complex(v) for v in MATERIALS[name])
        lines = ['Title: t']
        for kind, radius in (('3 1 0 1 0', RADIUS + d), ('4 1 0 1 0', RADIUS)):
            points = circle(radius)
            lines += ['Segment: s' + kind[0], 'properties: ' + kind, *(' '.join(f'{v:.17g}' for v in (*a, *b)) for a, b in zip(points, points[1:]))]
        text = '\n'.join(lines + ['IBCS_Resistances:', 'Dielectrics:', f'1 {eps.real} {eps.imag} {mu.real} {mu.imag}', ''])
        for order in (1, 2):
            with execution_scope(dict(factorization='dense', assembly_threads=1, blas_threads=1, rhs_compression='off', mesh_strategy='global',
                                      basis_order=order, enforce_mesh_density=False), limit_blas=True):
                result = solve_monostatic_rcs_2d(build_geometry_snapshot(*parse_geometry(text)), [f], [0.], geometry_units='meters', material_base_dir='.',
                                                 strict_quality_gate=False, compute_condition_number=True)
            k0 = 2 * np.pi * f / C0
            sigma = [abs(complex(r['rcs_amp_real'], r['rcs_amp_imag'])) ** 2 / 4 / k0 for r in (result['co_solved_samples'][p][0] for p in ('VV', 'HH'))]
            meta = result['metadata']
            print('ONE ' + json.dumps(dict(case=[name, d, f], order=order, sigma=sigma, condition=meta['condition_est_max'], residual=meta['residual_norm_max'],
                                           n=meta['dense_largest_system'])), flush=True)


def main():
    for tree in map(os.path.abspath, sys.argv[1:]):
        env = dict(os.environ, PYTHONPATH=os.pathsep.join((tree, os.path.join(tree, 'tools', 'GHOST'))))
        workers = []
        for part in range(4):
            w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker'], env=env, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            w.stdin.write(json.dumps(CASES[part::4])), w.stdin.close()
            workers.append(w)
        found = {}
        for one in (json.loads(line[4:]) for w in workers for line in w.stdout if line.startswith('ONE ')):
            found[tuple(one['case']), one['order']] = one
        print(os.path.basename(tree))
        for case in CASES:
            name, d, f = case
            true = exact(*MATERIALS[name], d, f)
            line = f'   {name:18s} {d * 1e3:g} mm {f:4g} GHz: exact VV {10 * np.log10(true[0]):6.2f} HH {10 * np.log10(true[1]):6.2f} dBm'
            for order in (1, 2):
                one = found.get((case, order))
                line += ' | failed' if one is None else (f' | {("linear", "quadratic")[order - 1]}: error ' + ' '.join(f'{10 * np.log10(s / t):+.4f}' for s, t in zip(one['sigma'], true))
                                                         + f' dB, condition {one["condition"]:.0e}' + (' REFUSED' if one['condition'] > 1e6 else '') + f', residual {one["residual"]:.0e}')
            print(line, flush=True)


if __name__ == '__main__':
    worker() if sys.argv[1] == '--worker' else main()
