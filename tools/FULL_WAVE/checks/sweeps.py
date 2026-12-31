"""Frequency and impedance trials with independent Mie and Galerkin fields."""
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.linalg import lu_factor, lu_solve, solve
from scipy.sparse.linalg import gmres, LinearOperator
from .equations import radial, transmission
from .metrics import report, score
from .reference import incidence, matrix, incident, C, ETA
from orchestration.checks.full_wave import bodies

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'orchestration/reviews/UPD-264'))
import exact


def surface(ka, zeta):
    """Normalized backscatter (radius=1) for a uniform Leontovich sphere."""
    n = np.arange(1, 29)[:, None]
    r, h = radial(n, ka)
    electric = (r[..., 1]-1j*zeta*r[..., 0])/(h[..., 1]-1j*zeta*h[..., 0])
    magnetic = (r[..., 0]+1j*zeta*r[..., 1])/(h[..., 0]+1j*zeta*h[..., 1])
    return 1j/ka*((-1.)**n*(n+.5)*(electric-magnetic)).sum(0)


def cutoffs():
    for eps in [3.-.03j, 10.-.01j]:
        x = np.linspace(.8, 7., 101)
        thickness = np.pi*.1
        radius = .1
        k = x/radius
        core = radius-thickness/k
        truth = np.array([exact.sphere(a, [(radius, eps, 1)], wave*C/(2e9*np.pi))
                          for a, wave in zip(core, k)])
        start = perf_counter()
        zeta = 1j*np.tan(np.sqrt(eps)*thickness)/np.sqrt(eps)
        f = radius*surface(x, zeta)
        report('normal_impedance', start, eps=str(eps), normalized_thickness=.05,
               impedance_ohm=str(ETA*zeta), **score(f, truth))


def interpolation():
    x = np.linspace(1., 6., 1281)
    for kind in ('pec', 'dielectric', 'hard'):
        def field(y):
            if kind == 'dielectric':
                return transmission(y, 12.-.002j, 1., 'exact')[0]
            return surface(y, 0. if kind=='pec' else (1.+320j)/ETA)
        ref = field(x)
        for stride in [64, 16, 4]:
            start = perf_counter()
            a = x[::stride]
            f = CubicSpline(a, field(a))(x)
            held_out = np.arange(stride//2, len(x), stride)
            delta = abs(f[held_out]-field(x[held_out]))/np.maximum(abs(f[held_out]), .01*abs(ref).max())
            report('cubic_frequency', start, kind=kind, stride=stride, probes=len(held_out),
                   max_probe_rel=float(delta.max()), **score(f, ref))


def reuse():
    t = bodies.ball_mesh(.1, 1)
    m = incidence(t)
    ghz = 1.
    k0 = 2*np.pi*ghz*1e9/C
    a = matrix(t, k0)
    lu = lu_factor(a)
    pre = LinearOperator(a.shape, matvec=lambda x: lu_solve(lu, x), dtype=a.dtype)
    r, v, h = bodies.looks_of(np.arange(8.)*45., np.zeros(8))
    for df in [.001, .01, .05, .1, .2]:
        k = (1+df)*k0
        b = m.T @ incident(t, k, r, v)
        z = matrix(t, k)
        truth = -1j*k/(4*np.pi)*np.sum(b*solve(z, b), 0)
        for method in ['fresh', 'reuse']:
            counts = []
            start = perf_counter()
            if method == 'fresh':
                u = solve(z, b)
            else:
                columns = []
                for rhs in b.T:
                    x, info = gmres(z, rhs, M=pre, rtol=1e-7, callback=counts.append,
                                    callback_type='pr_norm')
                    if info:
                        raise ValueError("Frequency correction failed")
                    columns.append(x)
                u = np.column_stack(columns)
            field = -1j*k/(4*np.pi)*np.sum(u*b, 0)
            report(method, start, relative_frequency=df, steps=len(counts), **score(field, truth))


if __name__ == '__main__':
    cutoffs()
    interpolation()
    reuse()
