"""Large round radomes against the exact series: how accurate are the results that GHOST refuses for their condition number?

    round_radomes.py CHECKOUT [DIAMETER,DIAMETER [metal [app]]]  diameters in wavelengths at 10 GHz (3 cm); `metal`: only those with metal inside;
                                                                 `app`: with the app's limit, so that a refused body gets its second solve

A dielectric ring, empty or with a metal cylinder of a quarter of its radius inside, solved as the app does (Automatic, certified, 4 threads),
but with the condition limit lifted. The truth is Mie's series with 40 digits, complex, for the way back to the radar. Printed: GHOST's condition
number, whether the app's limit of 1e6 would refuse the body, and the error of the field. Needs mpmath.
"""
import os
import sys
import time

import mpmath as mp
import numpy as np

W, F, C0 = .0299792458, 10., .299792458
SKINS = {'half-wave wall, eps 3.2-0.03j': (.28, 3.2 - .03j), 'thin wall, eps 4.4-0.07j': (.05, 4.4 - .07j)}


def exact(outer, wall, eps, core):
    """Sum of the series for VV (field H along the axis) and HH; lengths in wavelengths."""
    with mp.workdps(40):
        k0, k1 = 2 * mp.pi, 2 * mp.pi * mp.sqrt(mp.mpc(eps))
        a, b, c, out = mp.mpf(outer - wall), mp.mpf(outer), mp.mpf(core), []
        for medium, hard in ((mp.mpc(eps), 1), (mp.mpc(1), 0)):
            total = mp.mpc(0)
            for n in range(int(k0 * b + 12 * (k0 * b) ** (1 / 3) + 12)):
                if core:
                    p, q = mp.bessely(n, k0 * c, hard), mp.besselj(n, k0 * c, hard)
                    g = k0 * (mp.besselj(n, k0 * a, 1) * p - mp.bessely(n, k0 * a, 1) * q) / (mp.besselj(n, k0 * a) * p - mp.bessely(n, k0 * a) * q)
                else:
                    g = k0 * mp.besselj(n, k0 * a, 1) / mp.besselj(n, k0 * a)
                s = k1 / medium
                p, q = g * mp.bessely(n, k1 * a) - s * mp.bessely(n, k1 * a, 1), g * mp.besselj(n, k1 * a) - s * mp.besselj(n, k1 * a, 1)
                ratio = s * (mp.besselj(n, k1 * b, 1) * p - mp.bessely(n, k1 * b, 1) * q) / (mp.besselj(n, k1 * b) * p - mp.bessely(n, k1 * b) * q)
                j, dj = mp.besselj(n, k0 * b), mp.besselj(n, k0 * b, 1)
                h, dh = mp.hankel2(n, k0 * b), dj - 1j * mp.bessely(n, k0 * b, 1)
                total += (2 if n else 1) * (-1) ** n * -(k0 * dj - ratio * j) / (k0 * dh - ratio * h)
            out.append(complex(total))
    return np.array(out)


def circle(radius, turn):
    """A clockwise polygon (turn 1) with the area of the circle, its sides shorter than a third of a wavelength."""
    n = 4 * int(np.ceil(2 * np.pi * radius / .3 / 4))
    t = -turn * 2 * np.pi * np.arange(n + 1) / n
    radius *= W * np.sqrt(np.pi / (.5 * n * np.sin(2 * np.pi / n)))
    points = np.stack([radius * np.cos(t), radius * np.sin(t)], 1)
    points[-1] = points[0]
    return points


def main():
    tree = os.path.abspath(sys.argv[1])
    sys.path[:0] = [tree, os.path.join(tree, 'tools', 'GHOST')]
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.runs.setup import DEFAULT_QUALITY
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
    diameters = [float(v) for v in sys.argv[2].split(',')] if len(sys.argv) > 2 else [6., 12., 24.]
    rows = []
    for diameter in diameters:
        for skin, (wall, eps) in SKINS.items():
            for core in ((0., diameter / 8) if 'metal' not in sys.argv[3:] else (diameter / 8,)):
                parts = [('3 -20 0 1 0', circle(diameter / 2, 1)), ('3 -20 0 1 0', circle(diameter / 2 - wall, -1))] + ([('2 -20 0 0 0', circle(core, 1))] if core else [])
                lines = ['Title: t']
                for i, (kind, points) in enumerate(parts):
                    lines += [f'Segment: s{i}', 'properties: ' + kind, *(' '.join(f'{v:.17g}' for v in (*a, *b)) for a, b in zip(points, points[1:]))]
                text = '\n'.join(lines + ['IBCS_Resistances:', 'Dielectrics:', f'1 {eps.real} {eps.imag} 1 0', ''])
                started, name = time.perf_counter(), f'{diameter:4.0f} wavelengths, {skin}, {"metal inside" if core else "empty":12s}'
                quality = DEFAULT_QUALITY if 'app' in sys.argv[3:] else dict(DEFAULT_QUALITY, condition_est_max=1e12)
                try:
                    with execution_scope(dict(factorization='automatic', mesh_strategy='adaptive', assembly_threads=4, blas_threads=4), limit_blas=True):
                        solved = solve_monostatic_rcs_2d_certified(build_geometry_snapshot(*parse_geometry(text)), [F], [0., 31., 77., 142.], geometry_units='meters', material_base_dir='.',
                                                                   quality_thresholds=quality)
                except Exception as error:
                    print(f'{name}: no result: {" ".join(str(error).split())[:260]}', flush=True)
                    continue
                field = np.array([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in solved['co_solved_samples'][pol]] for pol in ('VV', 'HH')])
                truth, meta = exact(diameter / 2, wall, eps, core), solved['metadata']
                # GHOST's amplitude is the sum of the series times one constant of size 4, its phase included.
                constant = 4 * np.exp(1j * np.angle(np.sum(field / truth[:, None])))
                off = (np.abs(field - constant * truth[:, None]).max(1) / np.abs(constant * truth))
                condition = meta['condition_est_max']
                rows.append((condition, off.max()))
                print(f'{name}: condition {condition:.1e} {"REFUSED in the app" if condition > 1e6 else "accepted":18s} error VV {off[0]:.1e}, HH {off[1]:.1e}, phase of the constant {np.degrees(np.angle(constant)):6.1f}, '
                      f'{meta["dense_largest_system"]} unknowns, {time.perf_counter() - started:.0f} s'
                      + (f', {meta["formulations"]["VV"][-110:]}' if 'app' in sys.argv[3:] else ''), flush=True)
    refused = [off for condition, off in rows if condition > 1e6]
    print(f'{len(rows)} results, {len(refused)} of them above the limit' + (f', with errors of at most {max(refused):.1e}' if refused else ''))


if __name__ == '__main__':
    main()
