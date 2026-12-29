"""Small helpers of the GHOST reviewer: geometry from arrays, solves by each backend, and references that don't come from GHOST."""
import math
import os
import sys
import time
import warnings

import numpy as np
from scipy import special as sp

warnings.simplefilter('ignore')
C0, ETA0 = 299792458., 376.730313668


def snapshot(parts, impedances='', dielectrics='', title='case'):
    """parts: [(properties, points, closed)] in meters."""
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    lines = ['Title: ' + title]
    for i, (properties, points, closed) in enumerate(parts):
        points = np.asarray(points, float)
        ends = np.roll(points, -1, axis=0) if closed else points[1:]
        lines += ['Segment: part{} {}'.format(i, properties.split()[0]), 'properties: ' + properties]
        lines += [' '.join('{:.17g}'.format(v) for v in (*a, *b)) for a, b in zip(points, ends)]
    text = '\n'.join(lines + ['IBCS_Resistances:', impedances, 'Dielectrics:', dielectrics, ''])
    return build_geometry_snapshot(*parse_geometry(text))


def options(kind='dense', order=1, **more):
    base = dict(basis_order=order, mesh_strategy='global', factorization='dense' if kind == 'dense' else 'compressed',
                assembly_threads=1, blas_threads=1)
    base.update(more)
    return base


def mono(snap, ghz, angles, kind='dense', order=1, **more):
    """-> dict(VV=complex amplitudes, HH=..., meta). kind: dense, fmm, h (hierarchical)."""
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    return _run(solve_monostatic_rcs_2d, kind, order, more, snap, [ghz], list(map(float, angles)))


def bi(snap, ghz, inc, obs, kind='dense', order=1, **more):
    from ghost_backend.twod.solver import solve_bistatic_rcs_2d
    return _run(solve_bistatic_rcs_2d, kind, order, more, snap, [ghz], list(map(float, inc)), list(map(float, obs)))


def _run(function, kind, order, more, *args):
    saved = {k: os.environ.get(k) for k in ('GHOST_2D_FMM', 'GHOST_HMATRIX_MIN_UNKNOWNS')}
    if kind == 'fmm':
        os.environ['GHOST_2D_FMM'] = '1'; os.environ['GHOST_HMATRIX_MIN_UNKNOWNS'] = '1'
    if kind == 'h':
        os.environ['GHOST_2D_FMM'] = '0'; os.environ['GHOST_HMATRIX_MIN_UNKNOWNS'] = '1'
    solver_kw = more.pop('solver', {})
    began = time.time()
    try:
        result = function(*args, geometry_units='meters', execution_options=options(kind, order, **more), **solver_kw)
    finally:
        for k, v in saved.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v
    out = {p: np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in result['co_solved_samples'][p]]) for p in ('VV', 'HH')}
    if len(args) == 4:
        out = {p: v.reshape(len(args[2]), len(args[3])) for p, v in out.items()}
    out['meta'], out['raw'], out['seconds'] = result['metadata'], result, time.time() - began
    return out


def width_db(amplitude, ghz):
    k = 2 * math.pi * ghz * 1e9 / C0
    return 10 * np.log10(np.maximum(abs(amplitude) ** 2 / (4 * k), 1e-30))


def layered(radii, media, core, ghz, pol, turn_deg):
    """My own series for concentric circles by a transfer of (u, du/dr/weight), with SciPy. exp(+jwt).

    radii from inside out, media [(eps, mu)] of the layers between radii[i] and radii[i+1] (len = len(radii)-1),
    core: 'pec', ('z', ohm) or (eps, mu). Returns amplitude B with sigma = |B|^2/4k, B = -4j sum a_n e^{..}
    """
    k0 = 2 * math.pi * ghz * 1e9 / C0
    big = max([k0 * radii[-1]] + [abs(k0 * np.sqrt(complex(e * m))) * radii[-1] for e, m in list(media) + ([core] if core != 'pec' and core[0] != 'z' else [])])
    top = int(k0 * radii[-1] + 6 * (k0 * radii[-1]) ** (1 / 3) + 14)
    total = np.zeros(np.size(turn_deg), complex)
    for n in range(top + 1):
        def pair(kind, k, r):
            f, d = {'j': (sp.jve, sp.jvp), 'y': (None, None)}[kind]
        # innermost value and flux
        r = radii[0]
        if core == 'pec':
            u, q = (0., 1.) if pol == 'HH' else (1., 0.)
        elif core[0] == 'z':
            z = core[1] / ETA0
            u, q = 1., 1j * k0 * (1 / z if pol == 'HH' else z)
        else:
            e, m = core
            k = k0 * np.sqrt(complex(e) * complex(m))
            u, q = 1., k * sp.jvp(n, k * r) / sp.jv(n, k * r) / (m if pol == 'HH' else e)
        for (e, m), a, b in zip(media, radii, radii[1:]):
            k = k0 * np.sqrt(complex(e) * complex(m)); w = m if pol == 'HH' else e
            # u = A J + B Y ; q = k(A J' + B Y')/w ; wronskian J Y' - J' Y = 2/(pi x)
            x = k * a
            J, Y, dJ, dY = sp.jv(n, x), sp.yv(n, x), sp.jvp(n, x), sp.yvp(n, x)
            det = 2 / (math.pi * x)
            s = q * w / k
            A, B = (u * dY - s * Y) / det, (s * J - u * dJ) / det
            x = k * b
            u, q = A * sp.jv(n, x) + B * sp.yv(n, x), k * (A * sp.jvp(n, x) + B * sp.yvp(n, x)) / w
        x = k0 * radii[-1]
        J, H, dJ, dH = sp.jv(n, x), sp.hankel2(n, x), sp.jvp(n, x), sp.h2vp(n, x)
        a_n = -(k0 * dJ * u - q * J) / (k0 * dH * u - q * H)
        total += a_n * (-1) ** n * (1 if n == 0 else 2) * np.cos(n * np.radians(turn_deg))
    return -4j * total


def circle(radius, count, center=(0., 0.), clockwise=True, phase=0.):
    t = phase + (-1 if clockwise else 1) * 2 * np.pi * np.arange(count) / count
    return np.column_stack((center[0] + radius * np.cos(t), center[1] + radius * np.sin(t)))


def peak(a, b):
    """Largest complex difference over the largest value of b."""
    return float(abs(np.asarray(a) - np.asarray(b)).max() / abs(np.asarray(b)).max())


def auto(snap, ghz, angles, certified=True, policy=None, **more):
    """What the window does by default: Automatic mesh, checked."""
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
    from ghost_backend.execution.options import efficient_defaults
    opts = dict(efficient_defaults(), assembly_threads=1, blas_threads=1); opts.update(more)
    began = time.time()
    result = solve_monostatic_rcs_2d_certified(snap, [ghz] if np.isscalar(ghz) else list(ghz), list(map(float, angles)), geometry_units='meters', execution_options=opts, mesh_convergence_policy=policy)
    out = {p: np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in result['co_solved_samples'][p]]) for p in ('VV', 'HH')}
    out['meta'], out['raw'], out['seconds'] = result['metadata'], result, time.time() - began
    return out
