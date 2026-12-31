"""Direct solution of symmetry blocks and checked multi-look reconstruction."""
from __future__ import annotations

from dataclasses import dataclass, field
from time import perf_counter
import warnings

import numpy as np
from scipy.linalg import lu_factor, lu_solve, LinAlgWarning

from .topology import check
from .assembly import reduce_rows


@dataclass
class Stats:
    seconds: dict = field(default_factory=dict)
    residual: float = 0.
    minimum_pivot: float = 1.
    solved_columns: int = 0
    alerts: list = field(default_factory=list)

    def record(self, name, start):
        self.seconds[name] = self.seconds.get(name, 0.)+perf_counter()-start


def factor_and_solve(z, b, stats, cancel=None):
    """One complex double LU and one solve for all selected incident waves."""
    check(cancel)
    tic = perf_counter()
    with warnings.catch_warnings():
        warnings.simplefilter('error', LinAlgWarning)
        try:
            lu = lu_factor(z, check_finite=False)
        except LinAlgWarning as error:
            raise ValueError("Singular current system. Check duplicate faces, gaps and frequency") from error
    stats.record('factor', tic)
    diag = np.abs(lu[0].diagonal())
    pivot = float(diag.min()/diag.max())
    stats.minimum_pivot = min(stats.minimum_pivot, pivot)
    check(cancel)
    tic = perf_counter()
    x = lu_solve(lu, b, check_finite=False)
    stats.solved_columns += b.shape[1]
    stats.record('solve', tic)
    check(cancel)
    tic = perf_counter()
    denom = np.maximum(np.linalg.norm(b, axis=0), 1.e-100)
    res = np.linalg.norm(z@x-b, axis=0)/denom
    error = float(np.max(res))
    if not np.isfinite(error) or error>1.e-6:
        raise ValueError(f"Unreliable linear solve, maximum relative residual {error:.3g}")
    stats.residual = max(stats.residual, error)
    stats.record('residual', tic)
    return x


def contract(receive, currents, mono=True):
    """Bilinear reaction. Last two indices are receive then transmit."""
    w = receive.reshape(len(receive), -1, 2)
    x = currents.reshape(len(currents), -1, 2)
    if mono:
        return np.einsum('nli,nlj->lij', w, x)
    if x.shape[1] != 1:
        raise ValueError("Bistatic calculation requires one incident direction")
    return np.einsum('nli,nj->lij', w, x[:, 0], optimize=True)


def row_plan(blocks):
    """Use one physical test per orbit even for multidimensional representations.

    For an invariant operator Z and lifts Pᵢ of a repeated sector, Z Pᵢ =
    Pᵢ A for the same reduced matrix A. Any signed unit row of any Pᵢ
    supplies a row of A. Choosing the smallest index across all the lifts
    permits the sectors to share the raw test.
    """
    source, plans = [], []
    for q in blocks:
        size = len(q.rows)
        n = q.lifts[0].shape[0]
        row = np.full(size, n, dtype=int)
        which = np.empty(size, dtype=int)
        sign = np.empty(size)
        for i,p in enumerate(q.lifts):
            c = p.tocsc()
            c.sort_indices()
            if np.any(np.diff(c.indptr)==0):
                raise ValueError("Empty symmetry orbit")
            start = c.indptr[:-1]
            take = c.indices[start]<row
            which[take] = i
            sign[take] = c.data[start[take]]
            row[take] = c.indices[start[take]]
        source.append(row)
        plans.append((row, which, sign))
    return np.unique(np.concatenate(source)), plans


def slab_rows(n):
    """Keep one raw work slab under about 128 MiB at typical sizes."""
    return min(2048, max(64, 8_388_608//n))


def assemble(operator, blocks, threads, cancel, stats):
    raw, plans = row_plan(blocks)
    if len(blocks)==1 and len(raw)==operator.size:
        start = perf_counter()
        z = operator.submatrix(raw, threads=threads, cancel=cancel)
        stats.record('assembly', start)
        return [z]
    out = [np.empty((len(q.rows), len(q.rows)), complex, order='C') for q in blocks]
    size = slab_rows(operator.size)
    for lo in range(0, len(raw), size):
        check(cancel)
        selected = raw[lo:lo+size]
        start = perf_counter()
        matrix = operator.submatrix(selected, threads=threads, cancel=cancel)
        stats.record('assembly', start)
        start = perf_counter()
        for z, q, (row, which, sign) in zip(out, blocks, plans):
            keep = (row>=selected[0]) & (row<=selected[-1])
            for i, p in enumerate(q.lifts):
                check(cancel)
                dest = np.flatnonzero(keep & (which==i))
                if len(dest):
                    ix = np.searchsorted(selected, row[dest])
                    scatter = np.zeros(len(selected),dtype=np.int32)
                    scatter[ix] = (dest+1)*sign[dest]
                    reduce_rows(matrix,p,threads,cancel,z,scatter)
        del matrix
        stats.record('reduction', start)
    return out


def solve_blocks(operator, blocks, b, w, *, threads, mono=True, cancel=None, stats=None):
    stats = stats or Stats()
    result = np.zeros((w.shape[1]//2, 2, 2), complex)
    matrices = assemble(operator, blocks, threads, cancel, stats)
    identity = len(blocks)==1 and len(blocks[0].rows)==operator.size
    def project(p, data):
        if identity:
            return data
        return reduce_rows(data.T,p,threads,cancel).T
    # Release the largest original matrices first.
    for idx in sorted(range(len(blocks)), key=lambda i: -len(blocks[i].rows)):
        check(cancel)
        q = blocks[idx]
        z, matrices[idx] = matrices[idx], None
        tic = perf_counter()
        if identity:
            rhs = b
        else:
            rhs = np.empty((len(q.rows), b.shape[1]*len(q.lifts)), complex, order='F')
            for target,p in zip(np.split(rhs,len(q.lifts),axis=1),q.lifts):
                reduce_rows(b.T,p,threads,cancel,target.T)
            rhs /= q.multiplicity[:, None]
        # Exact parity zeros occur at principal planes. Discard only
        # columns at roundoff relative to the original excitation.
        nonzero = np.max(abs(rhs), axis=0)>np.max(abs(b))*1.e-14
        stats.record('projection', tic)
        if not nonzero.any():
            continue
        x = np.zeros_like(rhs, order='F')
        x[:, nonzero] = factor_and_solve(z, rhs[:, nonzero], stats, cancel)
        del z
        tic = perf_counter()
        for p, u in zip(q.lifts, np.split(x, len(q.lifts), axis=1)):
            result += contract(project(p,w), u, mono)
        stats.record('far_field', tic)
        del rhs,x,u
    result *= -1j*operator.k0/(4*np.pi)
    if not np.isfinite(result).all():
        raise ValueError("Nonfinite scattered field")
    return result
