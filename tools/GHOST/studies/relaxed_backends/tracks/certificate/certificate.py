"""A-posteriori far-field certificate for an approximate solve of ``A x = b``.

Far field of angle j:  F_j = g_j^T x_j.   Exact error identity (dual weighted residual):

    F_j - F~_j = y_j^T r_j,      r_j = b_j - A x~_j,      A^T y_j = g_j.

A relaxed backend has an approximate operator A~ (or none), an approximate inverse M,
x~ = M b (possibly refined on A~) and can apply M^T, so y~ = M^T g costs one more solve
of the same width. Using y~ for y leaves a second order error |g - A^T y~| |x - x~|.

    r = (b - A~ x~) + (A~ - A) x~ = retained residual (free) + operator residual (needs exact A).

The report is only meaningful once x~ AND y~ are refined on A~ (retained residual term below a tenth
of the target): ``verdict`` checks that first.

* If exact A x~ can be streamed (n^2 coefficients, nothing stored) the identity gives the
  signed error of every angle: ``dual_correction``.
* Otherwise only ``count`` exact rows are drawn. ``sample_rows`` draws them; ``FieldCertificate``
  accumulates angle batches and reports

  - ``incoherent``: sqrt(sum_i |y_i r_i|^2). The error level IF residuals of different rows are
    uncorrelated. Needs few rows, independent of n. Not a bound.
  - ``signed`` and ``stderr``: unbiased estimate of y^T r with its standard error, about
    sqrt(n/count) times the incoherent level. A bound (up to confidence) that also covers
    coherent errors, but only certifies when the error is far below the target.
  - ``coherence``: pooled over angles, (sum |signed|^2 - stderr^2) / sum incoherent^2. Near or below
    its noise for uncorrelated rows; above it when the row errors add up in phase.

``remainder_skeleton`` continues each compressed list by about ``count`` ranks without storing it. The
result estimates (A~ - A) x~ itself: it corrects the fields and serves as control variate, so the same
sampled rows then certify what is left.

Nothing here sees an error of the coefficient source itself (quadrature, attenuation cut):
the exact rows must come from the strict coefficient oracle, not from the relaxed one.
"""
from dataclasses import dataclass
import numpy as np
import scipy.linalg as la

DB = 20/np.log(10)


@dataclass
class RowSample:
    """Two independent draws in each of ``strata`` equal-weight strata along ``order``."""
    rows: np.ndarray      # distinct row ids, ascending
    draws: np.ndarray     # (strata, 2) positions in ``rows``
    density: np.ndarray   # sampling density of every distinct row (sums to one over all n)
    n: int

    @property
    def count(self):
        return len(self.rows)


def sample_rows(n, count, order=None, weight=None, uniform=.5, rng=None):
    """Draw about ``count`` rows for the certificate.

    ``order``: spatial ordering (cluster tree permutation); strata are contiguous in it, so every
    region holding 2/count of the weight is visited twice. ``weight``: nonnegative guess of
    |y_i r_i|, e.g. row norm of y times row norm of A. ``uniform`` keeps that share of the
    draws independent of the guess, so a wrong guess costs at most a factor 1/uniform in variance.
    """
    rng = np.random.default_rng() if rng is None else rng
    order = np.arange(n) if order is None else np.asarray(order)
    p = np.full(n, 1./n)
    if weight is not None:
        w = np.asarray(weight, float)
        if w.shape != (n,) or not np.all(np.isfinite(w)) or np.any(w < 0):
            raise ValueError('Row weights must be finite, nonnegative and match the system.')
        if w.sum() > 0:
            p = uniform*p + (1-uniform)*w/w.sum()
    strata = max(2, int(count)//2)
    edges = np.cumsum(p[order]); edges[-1] = 1.
    t = (np.arange(strata)[:, None] + rng.random((strata, 2)))/strata
    ids = order[np.minimum(np.searchsorted(edges, t.ravel(), side='right'), n-1)]
    rows, inverse = np.unique(ids, return_inverse=True)
    return RowSample(rows, inverse.reshape(strata, 2), p[rows], n)


def existing_rows(rows, order, n):
    """Reuse exact rows the operator already stores (tree positions ``rows``, one random row per leaf).

    Neighbouring leaves are paired to one stratum, which can only overstate the standard error. Valid if
    the leaves have nearly equal sizes and the rows were drawn independently of the compression (a fresh
    validation sample, not rows that steered the cross approximation or the recompression).
    """
    rows = np.sort(np.asarray(rows)); rows = rows[:2*(len(rows)//2)]
    return RowSample(np.asarray(order)[rows], np.arange(len(rows)).reshape(-1, 2), np.full(len(rows), 1./n), n)


def dual_correction(y, residual):
    """y_j^T r_j of matching columns: the first order field error for a complete residual."""
    return np.einsum('ij,ij->j', y, residual)


class FieldCertificate:
    """Accumulate angle batches; ``report`` states the predicted dB errors.

    ``exact_rows``: count x n exact coefficients of ``sample.rows`` (or a callable returning A[rows] @ x).
    """
    def __init__(self, sample, exact_rows):
        self.sample = sample
        self.product = exact_rows if callable(exact_rows) else (lambda x: exact_rows @ x)
        self.parts = []

    def add(self, fields, x, y, rhs, retained_residual=None, exact_products=None, operator_estimate=None):
        """One batch. ``rhs`` and ``retained_residual`` (b - A~ x~) are full (n x angles) arrays.

        With a retained residual its exact dual sum is taken over all rows and only the
        operator part (A~ - A) x~ is sampled. ``operator_estimate``: a full estimate of (A~ - A) x~
        (``remainder_skeleton``); it is the control variate: its dual sum is reported as the correction
        to add to the fields and only what it leaves is sampled.
        """
        s = self.sample
        products = self.product(x) if exact_products is None else exact_products
        r = rhs[s.rows] - products
        algebraic = np.zeros(x.shape[1], complex)
        if retained_residual is not None:
            algebraic = dual_correction(y, retained_residual)
            r = r - retained_residual[s.rows]
        correction = np.zeros(x.shape[1], complex)
        if operator_estimate is not None:
            correction = dual_correction(y, operator_estimate)
            r = r - operator_estimate[s.rows]
        f = (y[s.rows]*r)/s.density[:, None]
        first, second = f[s.draws[:, 0]], f[s.draws[:, 1]]
        signed = .5*(first+second).mean(axis=0)
        variance = (abs(first-second)**2).sum(axis=0)/(4*len(first)**2)
        square = abs(f)**2*s.density[:, None]
        incoherent2 = .5*(square[s.draws[:, 0]]+square[s.draws[:, 1]]).mean(axis=0)
        self.parts.append((np.asarray(fields), algebraic, signed, np.sqrt(variance), np.sqrt(incoherent2), correction))

    def arrays(self):
        """fields, algebraic, signed, stderr, incoherent, correction of all angles.

        Corrected fields are fields + algebraic + correction; |signed| + 3 stderr bounds what they miss.
        """
        return [np.concatenate(v) for v in zip(*self.parts)]

    def report(self, depth=40., target=1e-4, sigma=3., peak=None):
        """Predicted max dB errors over the angles within ``depth`` dB of the peak.

        ``sigma`` multiplies the RMS levels: P(any of a few hundred angles beyond 3 RMS) is below 1%
        for the real part of a complex Gaussian error.
        """
        fields, algebraic, signed, stderr, incoherent, correction = self.arrays()
        size = abs(fields); keep = size >= size.max()*10**(-depth/20)
        a = size[keep]
        pooled = lambda v: float(np.mean((v[keep]/a)**2))
        level = pooled(incoherent)
        noise = pooled(stderr)
        coherence = (pooled(abs(signed))-noise)/level if level > 0 else 0.
        out = dict(rows=self.sample.count, angles=int(keep.sum()), depth_db=depth,
            db_algebraic=float(DB*np.max(abs(algebraic[keep])/a)),
            db_correction=float(DB*np.max(abs(correction[keep])/a)),
            db_incoherent=float(DB*sigma*np.max(incoherent[keep]/a)),
            db_signed_bound=float(DB*np.max((abs(signed[keep])+sigma*stderr[keep])/a)),
            db_signed=float(DB*np.max(abs(signed[keep])/a)),
            db_stderr=float(DB*np.max(stderr[keep]/a)),
            coherence=float(coherence), coherence_noise=float(noise/level) if level > 0 else 0.,
            peak_relative_incoherent=float(sigma*np.max(incoherent)/size.max()), target_db=target)
        return out


def verdict(report, target=1e-4, algebraic_share=.1):
    """(decision, rows): 'pass', 'refine', 'more_rows' or 'correct'.

    refine: the retained residual still moves the field by more than a tenth of the target; iterate the
    primal AND the dual solve on the retained operator first (an unconverged y makes every number here wrong).
    more_rows: the standard error, not the signed estimate, exceeds the target; ``rows`` would suffice.
    correct: too many rows would be needed; add the remainder correction, or tighten the operator.
    """
    if report['db_algebraic'] > algebraic_share*target:
        return 'refine', report['rows']
    if report['db_signed_bound'] <= target:
        return 'pass', report['rows']
    spread = report['db_signed_bound']
    needed = int(np.ceil(report['rows']*(spread/target)**2))
    return ('more_rows' if needed <= 4*report['rows'] else 'correct'), needed


def _strata(n, count, rng):
    count = min(count, n)
    edges = np.linspace(0, n, count+1)
    return np.unique(np.minimum((edges[:-1]+rng.random(count)*np.diff(edges)).astype(np.int64), n-1))


def _weights(value, n, floor=1e-3):
    if value is None:
        return np.ones(n)
    value = np.asarray(value, float); top = value.max()
    return np.maximum(value/top, floor) if top > 0 else np.ones(n)


def _pivots(value, drop):
    """Row interpolation value ~ P value[rows] by pivoted QR."""
    m = len(value)
    _, r, piv = la.qr(value.T, mode='economic', pivoting=True, check_finite=False)
    d = abs(np.diag(r)); k = max(1, int(np.count_nonzero(d > drop*d[0]))) if d[0] > 0 else 1
    P = np.zeros((m, k), complex); P[piv[:k]] = np.eye(k)
    if k < m and d[0] > 0:
        P[piv[k:]] = la.solve_triangular(r[:k, :k], r[:k, k:], check_finite=False).T
    return P, piv[:k]


def remainder_skeleton(fetch, u, v, count, rng, rounds=2, drop=1e-3, row_weight=None, column_weight=None):
    """(P, R, coefficients): what a compressed list dropped, A - u v ~ P @ R.

    ``fetch(rows, columns)`` returns exact coefficients of the list. ``count`` fresh random columns
    pick interpolation rows of the remainder, whose exact remainder rows form R. A second round
    replaces the random columns by the pivot columns of R, which finds a remainder concentrated
    near the edge of the list. This continues the list's cross approximation by about ``count``
    ranks without storing it. ``row_weight`` (RMS of y) and ``column_weight`` (RMS of x) make the
    pivoting goal oriented: equations and densities of different units share one list.
    """
    m, n = len(u), v.shape[1]
    wr = _weights(row_weight, m); wc = _weights(column_weight, n)
    columns, used = _strata(n, count, rng), 0
    for step in range(rounds):
        c = fetch(np.arange(m), columns) - u @ v[:, columns]
        P, rows = _pivots(wr[:, None]*c*wc[columns], drop)
        P = P*wr[rows]/wr[:, None]
        R = fetch(rows, np.arange(n)) - u[rows] @ v
        used += m*len(columns) + n*len(rows)
        if step + 1 < rounds:
            _, columns = _pivots(wc[:, None]*R.T*wr[rows], drop); columns = np.sort(columns)
    return P, R, used


def rounding_level(y, operator_abs2, x, unit=2.**-24):
    """RMS field error of independently rounded coefficients: unit sqrt(|y|^2^T |A|^2 |x|^2) per angle.

    ``operator_abs2(v)`` applies the matrix of squared magnitudes; no exact coefficient is needed.
    """
    return unit*np.sqrt(np.einsum('ij,ij->j', abs(y)**2, operator_abs2(abs(x)**2)))
