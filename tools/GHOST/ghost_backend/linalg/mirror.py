"""Checked reflection split for in-memory 2D double-precision LU."""
import math
import numpy as np
from scipy.linalg import lu_solve
from scipy.spatial import cKDTree

from ghost_backend.execution.metrics import timed_stage
from ghost_backend.linalg.products import adjoint_product
from ghost_backend.linalg.workspace import (_ordered_blocks, pass_workers, strict_lu_factor)


# Smaller systems rarely recover the cost of packing and checking the two blocks.
MIN_UNKNOWNS = 3072
MAX_SCALED_DEFECT = 1.e-12
ROOT_TWO = math.sqrt(2.)


def reflection(xy, blocks):
    """Find a bijection within each interface and side, including axis nodes.

    Distinct densities can occupy exactly the same point. Never match across
    blocks, and reject ambiguous nearest neighbours by testing P**2 == I.
    The coordinates only suggest a permutation. The matrix must also pass.
    """
    n = len(xy)
    if xy.shape != (n, 2) or not np.isfinite(xy).all():
        return None
    low, high = xy.min(axis=0), xy.max(axis=0)
    tol = 128 * np.finfo(float).eps * np.abs(xy).max()
    for axis in (1, 0):
        if high[axis] - low[axis] <= tol:
            continue
        target = np.full(n, -1, dtype=np.intp)
        for start, size in blocks:
            if not size:
                continue
            points = xy[start:start+size]
            image = points.copy()
            image[:, axis] = low[axis] + (high[axis] - points[:, axis])
            distance, index = cKDTree(points).query(image)
            if distance.max() > tol:
                break
            target[start:start+size] = start + index
        else:
            ids = np.arange(n)
            if (np.all(target >= 0) and np.array_equal(target[target], ids)
                    and np.count_nonzero(target == ids) <= n // 4):
                return target, axis
    return None


def _project(a, scaling, target, left, right, fixed, checkpoint):
    """Check every coefficient and pack Q.T @ B @ Q in bounded column strips.

    B is the equilibrated matrix, Q consists of paired sums and differences
    divided by sqrt(2), plus unit columns for fixed points. The diagonal
    blocks use both reflected entries to avoid favoring one half. Even if
    the geometry is symmetric, material assignments or signs may differ.
    """
    rows, cols, _ = scaling
    n, k = len(a), len(left)
    even = np.empty((n-k, n-k), complex, order='F')
    odd = np.empty((k, k), complex, order='F')
    reps = np.concatenate((left, fixed))
    # Two original columns per pair. Use the transpose for contiguous reads.
    width = max(1, (512 * 1024) // (16*n))

    def scaled(ids):
        block = a.T[ids]
        block /= rows
        block /= cols[ids, None]
        return block

    def pack(start):
        stop = min(start + width, k if start < k else len(reps))
        indices = reps[start:stop]
        u = scaled(indices)
        v = np.take(scaled(target[indices]), target, axis=1)
        error = float(np.max(np.abs(u - v)))
        if not error <= MAX_SCALED_DEFECT:
            return error
        u += v
        u *= .5
        if start < k:
            p, q = u[:, left], u[:, right]
            even[:k, start:stop] = (p + q).T
            odd[:, start:stop] = (p - q).T
            even[k:, start:stop] = ROOT_TWO * u[:, fixed].T
        else:
            even[:k, start:stop] = ROOT_TWO * u[:, left].T
            even[k:, start:stop] = u[:, fixed].T
        return error

    starts = [*range(0, k, width), *range(k, len(reps), width)]
    defect = 0.
    threads = min(4, pass_workers(a.nbytes))
    for error in _ordered_blocks(pack, starts, threads, 32*n*width):
        checkpoint()
        if not error <= MAX_SCALED_DEFECT:
            raise np.linalg.LinAlgError('Reflection defect exceeds the scaled coefficient tolerance.')
        defect = max(error, defect)
    return even, odd, defect


class MirrorLU:
    """Two pivoted complex128 LUs with full-space forward and adjoint solves."""

    @timed_stage('factorization')
    def __init__(self, a, scaling, target, axis, checkpoint):
        from ghost_backend.linalg.residual_spool import reserve_factor_workspace
        self.rows, self.cols, self.norm = scaling
        ids = np.arange(len(a))
        self.left = ids[ids < target]
        self.right = target[self.left]
        self.fixed = ids[ids == target]
        self.checkpoint = checkpoint
        # Admission still budgets an entire LU for a possible retry. Release
        # the build reservation once the half matrices are resident.
        with reserve_factor_workspace(a.nbytes, check_copy=True):
            even, odd, defect = _project(a, scaling, target, self.left, self.right,
                                         self.fixed, checkpoint)
        self.evidence = dict(reflected_coordinate='xy'[axis], even=len(even), odd=len(odd),
                             factor_bytes=even.nbytes+odd.nbytes, scaled_defect=defect)
        self.even = strict_lu_factor(even)
        checkpoint()
        self.odd = strict_lu_factor(odd)

    def solve(self, rhs, trans=0):
        b = np.asarray(rhs, complex)
        vector = b.ndim == 1
        if vector:
            b = b[:, None]
        rows, cols = (self.cols, self.rows) if trans else (self.rows, self.cols)
        i, j, fixed = self.left, self.right, self.fixed
        k = len(i)
        x = b / rows[:, None]
        even = np.empty((len(b)-k, b.shape[1]), complex, order='F')
        odd = np.empty((k, b.shape[1]), complex, order='F')
        p, q = x[i], x[j]
        np.add(p, q, out=even[:k])
        np.subtract(p, q, out=odd)
        del p, q
        even[:k] /= ROOT_TWO
        odd /= ROOT_TWO
        even[k:] = x[fixed]
        even = lu_solve(self.even, even, trans=trans, overwrite_b=True, check_finite=False)
        odd = lu_solve(self.odd, odd, trans=trans, overwrite_b=True, check_finite=False)
        x[i] = (even[:k] + odd) / ROOT_TWO
        x[j] = (even[:k] - odd) / ROOT_TWO
        x[fixed] = even[k:]
        x /= cols[:, None]
        return x[:, 0] if vector else x

    def probe(self, a, rhs, trans=0):
        """Certify condition probes against B in 1-norm (B.H in infinity-norm)."""
        rows, cols = (self.cols, self.rows) if trans else (self.rows, self.cols)
        norm = np.inf if trans else 1

        def size(values):
            return np.linalg.norm(values, ord=norm, axis=0)

        if rhs.ndim == 2:
            rows, cols = rows[:, None], cols[:, None]
        x = self.solve(rhs, trans)
        for attempt in range(3):
            self.checkpoint()
            if trans == 2:
                residual = rhs - adjoint_product(a, x)
            else:
                residual = rhs - (a.T if trans else a) @ x
            error = size(residual / rows)
            scale = self.norm * size(x * cols) + size(rhs / rows)
            if np.isfinite(scale).all() and np.all(error <= 1.e-14 * scale):
                return x
            if attempt < 2:
                x += self.solve(residual, trans)
        raise np.linalg.LinAlgError('Reflection LU failed a full-matrix condition probe.')
