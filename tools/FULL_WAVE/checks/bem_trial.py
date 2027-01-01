"""Independent assembly, solve and far field with Bempp-cl. Optional developer check."""
import argparse
import contextlib
import importlib.metadata
import sys
from time import perf_counter, process_time

import numpy as np
from scipy.linalg import solve

from .bem_shapes import (K, GHZ, ETA, EPS, MU, WALL, RESISTANCE, KINDS, STORE,
                         shape, directions, channels)
from .metrics import report


def run(api, kind, level, regular, *, triangles=None):
    t = shape(kind, level) if triangles is None else triangles
    points, index = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    grid = api.Grid(points.T, index.reshape(-1, 3).T)
    f = api.function_space(grid, 'RWG', 0)
    h = api.function_space(grid, 'SNC', 0)
    np.testing.assert_array_equal(f.local2global, h.local2global)
    np.testing.assert_array_equal(f.local_multipliers, h.local_multipliers)
    pars = api.DefaultParameters()
    pars.quadrature.regular = regular
    pars.quadrature.singular = regular + 1
    kw = dict(parameters=pars, device_interface='numba', precision='double')
    op = api.operators.boundary

    def identity(source):
        return np.asarray(op.sparse.identity(source, f, f, **kw).weak_form().to_dense())

    def layer(kernel, wave=-K):
        return kernel(f, f, h, wave, assembler='dense', **kw).weak_form().to_dense()

    # The outgoing Green function in this API is exp(+ikR)/(4 pi R).
    te, curl = op.maxwell.electric_field, op.maxwell.magnetic_field
    m = f.global_dof_count
    T = layer(te)
    if kind == 'wall':
        z = WALL / ETA
        zi = z + .25*abs(z)
        w = zi / (zi+z)
        L, X, C = identity(f), identity(h), -layer(curl)
        Z = np.block([[T+w*z*L, C+(.5-w)*X], [C-(.5-w)*X, -T-L/(zi+z)]])
    elif kind == 'bulk':
        q = np.sqrt(EPS*MU)
        D = layer(te, -K*q)
        C = -layer(curl) - layer(curl, -K*q)
        Z = np.block([[T+MU/q*D, C], [C, -T-EPS/q*D]])
    elif kind == 'film':
        Z = T + RESISTANCE/ETA*identity(f)
    else:
        Z = T
    assert Z.shape == (len(Z), len(Z))
    dual = len(Z) == 2*m
    r, p = directions()

    def projection(direction, pol):
        @api.callable(complex=True, vectorized=True)
        def trace(x, n, domain, result):
            result[:] = np.cross(n.T, pol).T * np.exp(1j*K*(direction@x))
        return api.GridFunction(f, dual_space=h, fun=trace, parameters=pars).projections(h)

    def column(direction, pol):
        b = projection(direction, pol)
        if dual:
            b = np.r_[b, projection(direction, np.cross(direction, pol))]
        return b

    B = np.column_stack([column(d, e) for d, pair in zip(r, p) for e in pair])
    solution = solve(Z, B)
    test = B.reshape(len(Z), -1, 2)
    mono = -1j*K/(4*np.pi)*np.einsum('nli,nlj->lij', test, solution.reshape(test.shape))
    bi = -1j*K/(4*np.pi)*np.einsum('nli,nj->lij', test, solution[:, :2])

    # Independent far-field assembly for two fixed illuminations.
    far = api.operators.far_field.maxwell
    electric = far.electric_field(f, r.T, -K, **kw)
    if dual:
        magnetic = far.magnetic_field(f, r.T, -K, **kw)

    def direct(x):
        value = electric * api.GridFunction(f, coefficients=x[:m])
        if dual:
            value -= magnetic * api.GridFunction(f, coefficients=x[m:])
        return value

    field = np.stack([direct(x) for x in solution[:, :2].T], axis=2)
    other = np.einsum('lrc,clt->lrt', p, field)
    value = np.stack([channels(mono), channels(other)])
    metrics = dict(faces=len(t), unknowns=len(Z),
                   residual=float((np.linalg.norm(Z@solution-B, axis=0)/np.linalg.norm(B, axis=0)).max()),
                   far_error=float(abs(bi-other).max()/abs(other).max()),
                   reciprocity=float(abs(mono-mono.transpose(0, 2, 1)).max()/abs(mono).max()),
                   symmetry=float(abs(Z-Z.T).max()/abs(Z).max()))
    if not np.isfinite(value).all():
        raise ValueError('Nonfinite Bempp data')
    return value, metrics


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kinds', choices=KINDS, nargs='+', default=KINDS)
    p.add_argument('--levels', type=int, choices=range(5), nargs='+', default=(2, 3))
    p.add_argument('--regular', type=int, choices=range(3, 10), nargs='+', default=(4, 6))
    p.add_argument('--label', choices=['bem', 'probe'], default='bem')
    a = p.parse_args()
    STORE.mkdir(exist_ok=True, parents=True)
    with contextlib.redirect_stdout(sys.stderr):
        import bempp_cl.api as api
        import numba
    assert importlib.metadata.version('bempp-cl') == '0.4.2'
    for level in a.levels:
        for regular in a.regular:
            for kind in a.kinds:
                start, cpu = perf_counter(), process_time()
                path = STORE / f'{a.label}-{kind}-{level}-{regular}.npy'
                print(path, file=sys.stderr, flush=True)
                with contextlib.redirect_stdout(sys.stderr):
                    value, info = run(api, kind, level, regular)
                np.save(path, value)
                report('bempp-cl', start, kind=kind, level=level, regular=regular, ghz=GHZ,
                       bempp=importlib.metadata.version('bempp-cl'), numba=numba.__version__,
                       workers=numba.get_num_threads(), cpu_s=process_time()-cpu,
                       path=str(path), **info)


if __name__ == '__main__':
    main()
