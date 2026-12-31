"""Direct solution of symmetry blocks and checked multi-look reconstruction."""
from __future__ import annotations

from dataclasses import dataclass, field
from time import perf_counter
import warnings

import numpy as np
from scipy.linalg import lu_factor, lu_solve, LinAlgWarning

from .topology import check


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


def solve_blocks(operator, blocks, b, w, *, threads, mono=True, cancel=None, stats=None):
    stats = stats or Stats()
    result = np.zeros((w.shape[1]//2, 2, 2), complex)
    all_rows = np.unique(np.concatenate([q.rows for q in blocks]))
    tic = perf_counter()
    matrix = operator.submatrix(all_rows, threads=threads, cancel=cancel)
    stats.record('assembly', tic)
    for q in blocks:
        check(cancel)
        tic = perf_counter()
        if len(blocks)==1 and len(q.rows)==operator.size:
            z = matrix
        else:
            z = matrix[np.searchsorted(all_rows, q.rows)] @ q.lifts[0]
        rhs = np.column_stack([p.T@b for p in q.lifts])/q.multiplicity[:, None]
        # Exact parity zeros occur at principal planes. Discard only
        # columns at roundoff relative to the original excitation.
        nonzero = np.max(abs(rhs), axis=0)>np.max(abs(b))*1.e-14
        stats.record('projection', tic)
        if not nonzero.any():
            continue
        x = np.zeros_like(rhs)
        x[:, nonzero] = factor_and_solve(z, rhs[:, nonzero], stats, cancel)
        tic = perf_counter()
        for p, u in zip(q.lifts, np.split(x, len(q.lifts), axis=1)):
            result += contract(p.T@w, u, mono)
        stats.record('far_field', tic)
    result *= -1j*operator.k0/(4*np.pi)
    if not np.isfinite(result).all():
        raise ValueError("Nonfinite scattered field")
    return result
