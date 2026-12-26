"""Dense on a graphics card: a prototype for measuring. GHOST itself does not use it.

    python studies/gpu/card.py                     # speed of the card, then whole runs of GHOST: today's Dense, the FMM and the card
    python studies/gpu/card.py --bodies kite:14    # one body, as NAME:GHZ (see studies/fmm/compare.py)
    python studies/gpu/card.py --stand-in          # without a card: NumPy does the card's work, to check the method

Needs an NVIDIA card and CuPy, best in an environment of its own so that GRIM's stays as it is:

    py -m venv card
    card\\Scripts\\python -m pip install numpy scipy psutil "cupy-cuda13x[ctk]"
    card\\Scripts\\python studies/gpu/card.py

How it works: the processor computes the matrix as today. The card factors it in single precision, which every card does fast,
and corrects each solution with residuals in double precision until it is as exact as GHOST's. GHOST then runs all its checks
on the result: condition number, backward error and the comparison of two meshes.
"""
import argparse
import gc
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch
import warnings
import weakref

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
BODIES = ['kite:14', 'glass:8', 'kite:32', 'glass:16', 'duct:32']       # 4,632 to 16,044 unknowns
cp = la = None          # CuPy and its linear algebra, or NumPy and SciPy as a stand-in


def use(stand_in):
    global cp, la
    if stand_in:
        import scipy.linalg as la
        cp = np
    else:
        import cupy as cp
        import cupyx.scipy.linalg as la


def host(x):
    return x if cp is np else cp.asnumpy(x)


def wait():
    if cp is not np:
        cp.cuda.get_current_stream().synchronize()


def free():
    """Bytes that the card can still give."""
    if cp is np:
        return 1 << 62
    pool = cp.get_default_memory_pool()
    pool.free_all_blocks()
    return cp.cuda.Device().mem_info[0]


class CardLU:
    """Takes the place of ghost_backend.linalg.refined_lu.RefinedLU."""
    lu = piv = None                                                                  # GHOST only asks the solver
    seconds = dict.fromkeys(('to the card', 'factorization', 'solution', 'residual'), 0.)
    work = dict.fromkeys(seconds, 0.)                                                # bytes, then operations
    steps = []
    alive, peak = {}, 0                                                              # bytes of the matrices and factors
    fallbacks = []                                                                   # factored by the processor after all

    def __init__(self, matrix):
        self.n, self.target, self.max_corrections = len(matrix), 1e-13, 0
        if free() < 25*self.n**2:
            gc.collect()
        if free() < 25*self.n**2:
            raise MemoryError('The card has no room for {:,} unknowns.'.format(self.n))
        self.alive[id(self)] = 24*self.n**2
        weakref.finalize(self, self.alive.pop, id(self))
        CardLU.peak = max(CardLU.peak, sum(self.alive.values()))
        start = time.perf_counter()
        self.a = cp.asarray(matrix)
        wait()
        start = self.count('to the card', start, self.a.nbytes)
        blocks = [slice(i, i+256) for i in range(0, self.n, 256)]
        rows = cp.zeros(self.n)
        for s in blocks:
            rows = cp.maximum(rows, abs(self.a[:, s]).max(1))
        columns, sums = cp.empty(self.n), cp.empty(self.n)
        single = cp.empty((self.n, self.n), cp.complex64, order='F')
        for s in blocks:
            part = self.a[:, s]/rows[:, None]
            size = abs(part)
            columns[s] = size.max(0)
            sums[s] = size.sum(0)/columns[s]
            single[:, s] = part/columns[s]
        self.rows, self.columns, self.norm = rows, columns, float(sums.max())
        self.factor = la.lu_factor(single, overwrite_a=True, check_finite=False)
        if not bool(cp.isfinite(self.factor[0].diagonal()).all()):
            raise np.linalg.LinAlgError('The factors in single precision are not finite.')
        self.count('factorization', start, 8/3*self.n**3)

    def count(self, name, start, work):
        now = time.perf_counter()
        self.seconds[name] += now-start
        self.work[name] += work
        return now

    def solve(self, rhs, trans=0, return_residual=False):
        b = cp.asarray(np.asarray(rhs, complex).reshape(self.n, -1))
        # The balanced system is (A/rows/columns) (columns x) = b/rows, or its adjoint.
        left, right = (self.rows, self.columns) if trans == 0 else (self.columns, self.rows)
        size, x, residual, best = abs(b/left[:, None]).sum(0), cp.zeros_like(b), b, np.inf
        for step in range(8):
            start = time.perf_counter()
            candidate = x+la.lu_solve(self.factor, (residual/left[:, None]).astype(cp.complex64), trans=trans, check_finite=False)/right[:, None]
            wait()
            start = self.count('solution', start, 8*self.n*b.size)
            left_over = b-(self.a @ candidate if trans == 0 else (candidate.conj().T @ self.a).conj().T)
            error = float((abs(left_over/left[:, None]).sum(0)/(self.norm*abs(candidate*right[:, None]).sum(0)+size)).max())
            self.count('residual', start, 8*self.n*b.size)
            if not error < best/2:                  # also for NaN
                break
            x, residual, best = candidate, left_over, error
            if best <= self.target:
                break
        if not best <= 1e-12:
            raise np.linalg.LinAlgError('Corrections in double precision do not converge.')
        self.max_corrections = max(self.max_corrections, step)
        self.steps.append(step)
        shape = np.shape(rhs)
        return (host(x).reshape(shape), host(residual).reshape(shape)) if return_residual else host(x).reshape(shape)


def ghost_on_the_card():
    """GHOST with CardLU, and with Dense's own rule for the accuracy that a solution needs."""
    from ghost_backend.linalg import dense
    from ghost_backend.twod import solver
    condition, factor_double = dense.DenseFactor._condition, dense.DenseFactor._factor_double

    def target(self):
        if self.condition is None or not self.condition > 0:
            return dense.STRICT_TARGET
        return min(dense.LOOSE_TARGET, max(dense.STRICT_TARGET, dense.SOLUTION_ERROR/(2*self.condition)))

    def estimate(self):
        condition(self)
        if self.mixed is not None:
            self.mixed.target = target(self)

    def processor(self, *args, **kwargs):
        CardLU.fallbacks.append('{:,} unknowns: {}'.format(len(self.a), self.fallback_reason))
        return factor_double(self, *args, **kwargs)
    replaced = dict(_factor_double=processor, _refinement_target=target, _condition=estimate)
    return [patch.object(solver, 'RefinedLU', CardLU)]+[patch.object(dense.DenseFactor, *item) for item in replaced.items()]


def run(body, way, threads):
    """A certified run as GHOST's window makes it, 720 angles: (seconds, unknowns, largest mesh's backend, fields)."""
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.linalg.refined_lu import linear_precision
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
    from compare import geometry
    name, frequency = body.rsplit(':', 1)
    snapshot, folder, units = geometry(name)
    os.environ['GHOST_2D_FMM'] = str(int(way == 'FMM'))
    CardLU.seconds, CardLU.work, CardLU.steps = dict.fromkeys(CardLU.seconds, 0.), dict.fromkeys(CardLU.work, 0.), []
    CardLU.peak, CardLU.fallbacks = 0, []
    options = dict(factorization='compressed' if way == 'FMM' else 'dense', mesh_strategy='adaptive', assembly_threads=threads, blas_threads=threads)
    patches = ghost_on_the_card() if way == 'card' else ()
    start = time.perf_counter()
    for p in patches:
        p.start()
    try:
        with execution_scope(options, limit_blas=True), linear_precision('mixed' if way == 'card' else 'double'), warnings.catch_warnings():
            warnings.simplefilter('ignore')
            result = solve_monostatic_rcs_2d_certified(snapshot, [float(frequency)], np.arange(0., 360., .5).tolist(),
                                                       material_base_dir=folder, geometry_units=units)
    finally:
        for p in patches:
            p.stop()
    meta = result['metadata']
    fields = np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['co_solved_samples'][p]] for p in ('VV', 'HH')])
    return time.perf_counter()-start, meta['dense_largest_system'], meta['linear_backend'], fields


def rates(n=8192):
    """What the card and the processor reach, in thousand million operations a second."""
    import scipy.linalg as cpu
    rng = np.random.default_rng(0)
    a = np.asfortranarray(rng.standard_normal((n, n))+1j*rng.standard_normal((n, n)))
    found = {}
    start = time.perf_counter()
    card = cp.asarray(a)
    wait()
    found['to the card, GB/s'] = a.nbytes/1e9/(time.perf_counter()-start)
    for name, dtype in (('single', cp.complex64), ('double', cp.complex128)):
        for part in ('warm-up', 'factorization', 'product'):
            work = card.astype(dtype) if part != 'product' else card[:, :256].astype(dtype)
            matrix = card.astype(dtype) if part == 'product' else None
            wait()
            start = time.perf_counter()
            if part == 'product':
                matrix @ work
            else:
                la.lu_factor(work[:512, :512] if part == 'warm-up' else work, check_finite=False)
            wait()
            if part != 'warm-up':
                found['card, {}, {}'.format(part, name)] = (8*n*n*256 if part == 'product' else 8/3*n**3)/1e9/(time.perf_counter()-start)
            del work, matrix
    start = time.perf_counter()
    cpu.lu_factor(a, check_finite=False)
    found['processor, factorization, double'] = 8/3*n**3/1e9/(time.perf_counter()-start)
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--bodies', nargs='*', default=BODIES)
    parser.add_argument('--ways', nargs='*', default=['Dense', 'FMM', 'card'], choices=['Dense', 'FMM', 'card'])
    parser.add_argument('--threads', type=int, default=0, help='processor threads; all physical cores by default')
    parser.add_argument('--stand-in', action='store_true', help='NumPy in place of the card')
    args = parser.parse_args()
    sys.path[:0] = [str(ROOT), str(ROOT/'studies/fmm')]
    use(args.stand_in)
    import psutil
    threads = args.threads or psutil.cpu_count(logical=False)
    print('Processor: {} cores, {} threads used, {:.0f} GB'.format(psutil.cpu_count(logical=False), threads, psutil.virtual_memory().total/2**30))
    if not args.stand_in:
        card = cp.cuda.runtime.getDeviceProperties(0)
        print('Card: {}, {:.1f} of {:.1f} GB free, CuPy {}'.format(card['name'].decode(), free()/2**30, card['totalGlobalMem']/2**30, cp.__version__))
        for name, value in rates().items():
            print('  {:36s} {:8,.0f}'.format(name+('' if 'GB' in name else ', GFLOPS'), value), flush=True)
    for body in args.bodies:
        first = None
        for way in args.ways:
            try:
                seconds, unknowns, backend, fields = run(body, way, threads)
            except Exception as problem:            # out of memory, for one: the other ways can still work
                print('{:10s} {:6s} {}: {}'.format(body, way, type(problem).__name__, str(problem)[:200]), flush=True)
                continue
            first = fields if first is None else first
            line = '{:10s} {:6s} {:7,d} unknowns {:7.1f} s   differs by {:.0e}'.format(
                body, way, unknowns, seconds, (abs(fields-first).max(1)/abs(first).max(1)).max())
            if way == 'card':
                line += '   {}, at most {} corrections and {:.1f} GB, '.format(backend, max(CardLU.steps, default=0), CardLU.peak/2**30)+', '.join(
                    '{} {:.1f} s ({:.3g} G)'.format(name, value, CardLU.work[name]/1e9) for name, value in CardLU.seconds.items())
            print(line, flush=True)
            for fallback in CardLU.fallbacks if way == 'card' else ():
                print('           The processor had to factor in double precision. '+fallback, flush=True)


if __name__ == '__main__':
    main()
