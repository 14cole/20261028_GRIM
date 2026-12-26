"""Ways to get many angles out of one FMM operator, on one captured GHOST system.

    python strategies.py concurrency kite 3 TE
    python strategies.py iteration duct 3 TE

``concurrency``  one good approximate inverse, angles grouped in different ways.
``accuracy``     looser operator, inverse and stopping tolerances.
``iteration``    one grouping (32 angles together), different approximate inverses
                 and Krylov methods.

Prints one JSON line per method. Every solution is compared with dense LU, and
memory is counted from the arrays each method must keep.
"""
import argparse
import json
import time

import numpy as np
import scipy.linalg as la

from systems import capture, dense_matrix, study_scope
import krylov
from fmm import FMM
from precondition import HODLR, LeafJacobi, NearLU


class Bench:
    def __init__(self, name, frequency, polarization, tolerance, threads):
        self.system = s = capture(name, frequency, polarization, threads=threads)
        self.label = dict(geometry=name, frequency=frequency, polarization=polarization, unknowns=s.n, ka=s.ka)
        self.tolerance, self.threads = tolerance, threads
        self.fmm = FMM(s, 'skeleton', 1e-12, threads=threads)
        self.lu = la.lu_factor(dense_matrix(s, threads), overwrite_a=True, check_finite=False)

    def measure(self, method, call, angles, inverse_bytes=0, setup=0., repeats=1, **extra):
        s = self.system
        b = s.rhs(angles)
        exact = s.project(la.lu_solve(self.lu, b, check_finite=False), angles)
        seconds = []
        for _ in range(repeats):
            started = time.perf_counter()
            x, report = call(b)[:2]
            seconds.append(time.perf_counter()-started)
        field = s.project(x, angles)
        mib = s.n*16/2**20
        print(json.dumps(dict(self.label, method=method, angles=len(angles), seconds=min(seconds),
            ms_per_angle=1e3*min(seconds)/len(angles), spread=max(seconds)/min(seconds),
            iterations_median=float(np.median(report.iterations)), iterations_max=int(max(report.iterations)),
            products=report.products, passes=report.passes, converged=bool(report.converged),
            workspace_mib=report.vectors*mib, operator_mib=self.fmm.bytes/2**20,
            inverse_mib=inverse_bytes/2**20, inverse_seconds=setup,
            field_error=float(abs(field-exact).max()/abs(exact).max()), **extra)), flush=True)

    def inverse(self, kind, *args):
        started = time.perf_counter()
        made = kind(self.fmm, *args)
        return made, time.perf_counter()-started


def concurrency(bench, count):
    a, tol = bench.fmm, bench.tolerance
    inverse, setup = bench.inverse(HODLR, 1e-6, np.complex128)
    options = dict(inverse_bytes=inverse.bytes, setup=setup)
    every = np.arange(count)*360./count
    few = every[::max(1, count//45)]
    gmres = lambda b, **k: krylov.lockstep_gmres(a, b, inverse, tol, **k)
    bench.measure('gmres, one angle at a time', lambda b: krylov.one_at_a_time(a, b, inverse, tol), few, **options)
    bench.measure('gmres, one angle per thread',
                  lambda b: krylov.one_per_thread(a, b, inverse, tol, threads=bench.threads), few, **options)
    for width in (1, 4, 16, 64, 256):
        use = few if width == 1 else every
        bench.measure('refinement, batches', lambda b: krylov.in_batches(
            krylov.refined, a, b, inverse, tol, width), use, width=width, repeats=2, **options)
    bench.measure('gmres, batches', lambda b: krylov.in_batches(
        krylov.lockstep_gmres, a, b, inverse, tol, 64), every, width=64, repeats=2, **options)
    bench.measure('angular basis + refinement', lambda b: krylov.reduced(
        lambda *p, **k: krylov.in_batches(krylov.refined, *p, 64, **k), a, b, inverse, tol*.1), every,
        repeats=2, rank=int(krylov.angular_basis(bench.system.rhs(every), tol*1e-2)[0].shape[1]), **options)
    bench.measure('recycled subspace', lambda b: krylov.recycled(a, b, inverse, tol, width=32), every, **options)


def iteration(bench, count, steps):
    a, tol = bench.fmm, bench.tolerance
    angles = np.arange(count)*360./count
    inverses = [('none', None, ()), ('leaf blocks', LeafJacobi, ()), ('near-field LU', NearLU, ()),
                ('hierarchical 1e-2 single', HODLR, (1e-2, np.complex64)),
                ('hierarchical 1e-4 single', HODLR, (1e-4, np.complex64)),
                ('hierarchical 1e-4 double', HODLR, (1e-4, np.complex128)),
                ('hierarchical 1e-6 double', HODLR, (1e-6, np.complex128))]
    for name, kind, arguments in inverses:
        inverse, setup = (krylov.identity, 0.) if kind is None else bench.inverse(kind, *arguments)
        options = dict(inverse=name, setup=setup, inverse_bytes=getattr(inverse, 'bytes', 0))
        bench.measure('gmres', lambda b: krylov.lockstep_gmres(a, b, inverse, tol, steps=steps, restart=steps),
                      angles, **options)
        if name in ('leaf blocks', 'hierarchical 1e-4 double'):
            bench.measure('bicgstab', lambda b: krylov.lockstep_bicgstab(a, b, inverse, tol, steps=steps//2),
                          angles, **options)
            bench.measure('block gmres', lambda b: krylov.reduced(krylov.block_gmres, a, b, inverse, tol,
                          steps=max(4, min(steps, 1200//count))), angles, **options)
        if kind is HODLR:
            bench.measure('refinement', lambda b: krylov.refined(a, b, inverse, tol), angles, **options)


def accuracy(bench, count):
    """What a looser operator, inverse and stopping rule would save."""
    exact = bench.fmm
    angles = np.arange(count)*360./count
    for engine in ('skeleton', 'spectral'):
        for tolerance in (1e-12, 1e-9, 1e-6, 1e-4):
            bench.fmm = a = FMM(bench.system, engine, tolerance, threads=bench.threads, near=exact.near, tree=exact.tree)
            inverse, setup = bench.inverse(HODLR, max(1e-6, tolerance), np.complex128)
            bench.measure('refinement, batches', lambda b: krylov.in_batches(
                krylov.refined, a, b, inverse, max(tolerance, 1e-10), 64), angles, width=64, repeats=2, setup=setup,
                inverse_bytes=inverse.bytes, engine=engine, fmm_tolerance=tolerance, near_seconds=exact.near_seconds,
                far_seconds=a.far_seconds, far_mib=(a.bytes-a.storage()['near'])/2**20)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('study', choices=('concurrency', 'iteration', 'accuracy'))
    p.add_argument('geometry'); p.add_argument('frequency', type=float); p.add_argument('polarization')
    p.add_argument('--angles', type=int); p.add_argument('--threads', type=int, default=4)
    p.add_argument('--tolerance', type=float, default=1e-10); p.add_argument('--steps', type=int, default=200)
    a = p.parse_args()
    with study_scope(threads=a.threads):
        bench = Bench(a.geometry, a.frequency, a.polarization, a.tolerance, a.threads)
        if a.study == 'concurrency':
            concurrency(bench, a.angles or 361)
        elif a.study == 'accuracy':
            accuracy(bench, a.angles or 361)
        else:
            iteration(bench, a.angles or 32, a.steps)


if __name__ == '__main__':
    main()
