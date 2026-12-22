"""Hierarchical (H-matrix) operator assembled from coefficient queries.

Panels are clustered by the spatial bisection of ``spatial_order``; a block of
two clusters is admissible when ``min(diam) <= ETA * dist`` of their bounding
boxes, inflated by each cluster's largest panel. Relaxing the diameter
test beyond the gap requires small clusters and well-separated supports.
Inadmissible leaf blocks are evaluated exactly by the coefficient oracle
with its near, junction, thin-gap and acute-corner quadrature. The admissible blocks of one
row cluster at one tree level (its interaction list) are compressed together
by a batched adaptive cross approximation that only evaluates selected rows
and columns, then recompressed by QR/SVD. Short lists with little predicted
gain use one full query and, where affordable, a direct thin SVD. The
hierarchical path does not materialize the complete system for compression.

The approximation is not certified by a deterministic bound. Its error is
measured: stratified random samples contribute exactly evaluated rows (every
leaf while the sample-storage cap permits), whose
complete row error ``sum_j |A_ij - H_ij|`` is compared with the operator norm
after assembly, and the same exact rows check every published solve's
residual (``hmatrix_factor``).
"""
import math
import secrets
import zlib
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import numpy as np
import scipy.linalg as la
from ghost_backend.linalg.hierarchical import spatial_order, HierarchicalRejected
from ghost_backend.execution.errors import OperatorIntegrityError
from ghost_backend.execution.metrics import timed_stage
from ghost_backend.execution.runtime import ScopedValue
from ghost_backend.linalg.products import adjoint_product

# Unknowns from which the compressed backend assembles this operator instead
# of evaluating every coefficient tile (see NUMERICAL_METHODS.md, "Hierarchical
# 2-D operator"); GHOST_HMATRIX_MIN_UNKNOWNS overrides it, 0 disables it.
HMATRIX_MIN_UNKNOWNS = 1024
# Leaf clusters hold about this many distinct points: coincident densities
# (coatings, region interfaces) multiply the unknowns per leaf (at most 512,
# the inverse tree's leaf limit).
LEAF = 128
# Admit moderately separated groups only if the support boxes are at
# least three local panel lengths apart. Both the planner and the solver
# use ClusterTree.partition. Intersecting supports always stay dense.
ETA = 2.25
# Relaxing the diameter test for large clusters can double the rank and
# inflate transient QR workspace. Cap both sides symmetrically so one
# additional pair represents at most 16 MiB of complex128 coefficients.
EXTENDED_CLUSTER_LIMIT = 1024
# Cached float64 row and column scales for the mixed sheet residual check.
SHEET_SCALING_BYTES_PER_DOF = 2 * np.dtype(float).itemsize
# Mean row-sum error target of one compressed interaction list, relative to
# the sampled operator norm ||A||_inf. Rows meet about one list per tree level.
TOLERANCE = 1e-12
# The measured relative row error after assembly must stay below this.
OPERATOR_ERROR_LIMIT = 1e-11
# Aim for at least this many exact rows and one per leaf, subject to the byte cap.
SAMPLE_MIN_ROWS = 64
SAMPLE_BYTES = 256 * 1024**2
# The coefficient oracles cap one query at 16 MiB of 24-byte entries.
QUERY_ENTRIES = (16 * 1024**2) // 24
# Queries of the retained operator contain complex coefficients without the
# native oracle's extra error array. The inverse fallback shares this cap.
DENSE_QUERY_BYTES = 16 * 1024**2
DENSE_FALLBACK_LIMIT = math.isqrt(DENSE_QUERY_BYTES // 16)
PROBES = 6
# Interaction lists whose expected rank stores more than this share of
# their coefficients are evaluated exactly instead.
DENSE_LIST_FRACTION = .5
DENSE_LIST_ENTRIES = 1 << 20
# Only attempt a direct economy SVD on small, fully evaluated far lists.
DIRECT_SVD_ENTRIES = 1 << 18
DIRECT_SVD_WIDTH = 320
# Lists of one level compressed first to calibrate the level's rank guess.
PILOT_LISTS = 8
MAX_PASSES = 64
LARGE_LIST_MIN_DIMENSION = 8192
# Combined adjoint-result allowance across all active workers, instead of a
# complete tree's block contributions. One oversized row per worker may exceed
# its share; each such output is at most one n-by-RHS complex array.
ADJOINT_BATCH_BYTES = 16 * 1024**2
_PRODUCT_EXECUTOR = ScopedValue('ghost_hmatrix_product_executor', default=None)


class _ProductExecutor:
    """One lazily started team owned by a product/factorization scope.

    No executor is attached to the operator, so overlapping callers cannot
    borrow or close each other's workers. Failed calls cancel queued work and
    join running functions before exposing the error or reusing this team.
    """
    def __init__(self, operator, workers):
        self.operator, self.workers, self.pool = operator, workers, None

    def map(self, function, items):
        from concurrent.futures import wait
        if self.pool is None:
            self.pool = ThreadPoolExecutor(max_workers=self.workers, thread_name_prefix='ghost-hmatrix')
        futures = []
        finished = False
        try:
            for item in items:
                self.operator.checkpoint()
                futures.append(self.pool.submit(function, item))
            result = []
            for future in futures:
                while not future.done():
                    self.operator.checkpoint()
                    wait((future,), timeout=.05)
                self.operator.checkpoint()
                result.append(future.result())
            finished = True
            return result
        finally:
            if not finished:
                for future in futures:
                    future.cancel()
                if futures:
                    wait(futures)

    def close(self):
        if self.pool is not None:
            self.pool.shutdown(wait=True)
            self.pool = None


class HMatrixRejected(HierarchicalRejected):
    pass


class TransmissionCorrectionRejected(HMatrixRejected):
    """The retained transmission equations still fail after correction."""


class SheetCorrectionRejected(HMatrixRejected):
    """A finite hierarchical sheet solution still missed the bound after correction."""


def minimum_unknowns():
    from ghost_backend.execution.options import environment_value
    raw = environment_value('GHOST_HMATRIX_MIN_UNKNOWNS', '').strip()
    if not raw:
        return HMATRIX_MIN_UNKNOWNS
    try:
        value = int(raw)
    except ValueError:
        raise ValueError('GHOST_HMATRIX_MIN_UNKNOWNS must be a nonnegative integer.')
    if value < 0:
        raise ValueError('GHOST_HMATRIX_MIN_UNKNOWNS must be a nonnegative integer.')
    return value


def selected(n):
    """Whether a compressed system of ``n`` unknowns uses the hierarchical operator."""
    threshold = minimum_unknowns()
    return threshold > 0 and int(n) >= threshold


def multiplicity(coordinates):
    """Unknowns per distinct coordinate (coincident densities share points)."""
    coordinates = np.asarray(coordinates, float)
    if not len(coordinates):
        return 1.
    span = max(float(np.ptp(coordinates)), 1e-300)
    distinct = len(np.unique(np.round(coordinates/span, 12), axis=0))
    return max(1., len(coordinates)/max(1, distinct))


def leaf_size(coordinates):
    return int(min(512, max(LEAF, round(LEAF*multiplicity(coordinates)))))


def configuration_unsupported():
    """Configuration exclusion shared by execution and memory planning."""
    from ghost_backend.execution.options import option
    if option('compressed_far_method', 'full') != 'full':
        return 'experimental compressed_far_method requested'
    return None


def unsupported(oracle):
    """Why a coefficient oracle keeps the tile operator, or None."""
    reason = configuration_unsupported()
    if reason is not None:
        return reason
    if hasattr(oracle, 'oracles'):
        reasons = [unsupported(source) for source in oracle.oracles]
        return next((reason for reason in reasons if reason is not None), None)
    if not hasattr(oracle, 'mesh') or not hasattr(oracle, 'get_with_error'):
        return 'oracle without mesh geometry'
    if getattr(oracle, 'hmatrix_rejected', None):
        return oracle.hmatrix_rejected
    if getattr(oracle, 'kind', None) == 'thin' and getattr(oracle, 'B', 0) != 0:
        # Every coefficient column is a solve with the inverse mass matrix.
        return 'thin dielectric layer with a magnetic contrast couples rows through the inverse mass matrix'
    return None


def support_radius(mesh, coordinates):
    """Largest adjacent panel length at each DOF coordinate (basis support)."""
    from scipy.spatial import cKDTree
    nodes = np.asarray([node.xy for node in mesh.nodes], float)
    radius = np.zeros(len(nodes))
    for element in mesh.elements:
        for node in element.node_ids:
            radius[node] = max(radius[node], float(element.length))
    # Different interfaces may have coincident nodes. A nearest-neighbour
    # tie must not pick the shorter basis support.
    points, ids = np.unique(nodes, axis=0, return_inverse=True)
    if len(points) != len(nodes):
        shared = np.zeros(len(points))
        np.maximum.at(shared, ids.ravel(), radius)
        nodes, radius = points, shared
    distance, nearest = cKDTree(nodes).query(np.asarray(coordinates, float))
    longest = float(radius.max()) if len(radius) else 0.
    # A DOF not located on a mesh node keeps the conservative global value.
    return np.where(distance <= 1e-9 * max(longest, 1e-300) + 1e-15, radius[nearest], longest)


class ClusterTree:
    """Bisection tree in ``spatial_order``'s permutation: clusters are ranges."""
    def __init__(self, coordinates, radius, leaf):
        n = len(coordinates)
        from ghost_backend.execution.options import hmatrix_experiment
        mode = hmatrix_experiment()
        self.experiment = mode
        self.contact = mode in ('contact', 'both')
        self.weighted = mode in ('weighted', 'both')
        self.order = spatial_order(coordinates, np.arange(n), leaf, contact=self.contact)
        self.position = np.empty(n, np.int64)
        self.position[self.order] = np.arange(n)
        xy = coordinates[self.order]
        pad = radius[self.order]
        start, stop, left, right, level, lo, hi = [], [], [], [], [], [], []
        max_radius = []
        pending = [(0, n, 0, -1, 0)]
        while pending:
            a, b, depth, parent, side = pending.pop()
            index = len(start)
            start.append(a); stop.append(b); level.append(depth)
            left.append(-1); right.append(-1)
            inflate = float(pad[a:b].max())
            max_radius.append(inflate)
            lo.append(xy[a:b].min(axis=0) - inflate); hi.append(xy[a:b].max(axis=0) + inflate)
            if parent >= 0:
                (left if side == 0 else right)[parent] = index
            # spatial_order splits every cluster above the leaf size at len//2.
            if b - a > leaf:
                mid = a + (b - a)//2
                pending.append((mid, b, depth+1, index, 1))
                pending.append((a, mid, depth+1, index, 0))
        self.start, self.stop = np.asarray(start), np.asarray(stop)
        self.left, self.right, self.level = np.asarray(left), np.asarray(right), np.asarray(level)
        self.lo, self.hi = np.asarray(lo), np.asarray(hi)
        self.diameter = np.linalg.norm(self.hi - self.lo, axis=1)
        self.max_radius = np.asarray(max_radius)

    def size(self, k):
        return int(self.stop[k] - self.start[k])

    def leaf(self, k):
        return self.left[k] < 0

    def distance(self, a, b):
        gap = np.maximum(0., np.maximum(self.lo[a] - self.hi[b], self.lo[b] - self.hi[a]))
        return float(np.linalg.norm(gap))

    def partition(self, eta):
        """Interaction lists: far[k] (admissible) and near[k] (dense) partners."""
        far, near = {}, {}
        pending = [(0, 0)]
        while pending:
            a, b = pending.pop()
            distance = self.distance(a, b)
            diameter = min(self.diameter[a], self.diameter[b])
            admissible = distance > 0 and diameter <= eta*distance
            if admissible and diameter > distance:
                admissible = (max(self.size(a), self.size(b)) <= EXTENDED_CLUSTER_LIMIT
                              and distance >= 3*max(self.max_radius[a], self.max_radius[b]))
            if admissible:
                far.setdefault(a, []).append(b)
            elif self.leaf(a) or self.leaf(b):
                near.setdefault(a, []).append(b)
            else:
                for x in (self.right[a], self.left[a]):
                    for y in (self.right[b], self.left[b]):
                        pending.append((x, y))
        for lists in (far, near):
            for k in lists:
                lists[k].sort(key=lambda c: self.start[c])
        return far, near


def _ranges(tree, partners):
    return [(int(tree.start[c]), int(tree.stop[c])) for c in partners]


def _range_ids(ranges):
    return np.concatenate([np.arange(a, b) for a, b in ranges]) if ranges else np.empty(0, np.int64)


class BlockRow:
    """One row cluster's partners at one level: dense ``u`` (v None) or ``u @ v``."""
    __slots__ = ('row', 'start', 'stop', 'ranges', 'columns', 'u', 'v', 'offsets', 'kind', 'checksum')

    def __init__(self, row, start, stop, ranges, u, v, kind=0):
        self.row, self.start, self.stop, self.ranges, self.kind = row, start, stop, ranges, kind
        self.columns = _range_ids(ranges)
        self.u, self.v = u, v
        self.offsets = np.r_[0, np.cumsum([b - a for a, b in ranges])].astype(np.int64)

        # Establish the baseline in the worker, before publishing or spooling.
        self.checksum = self._checksum()

    def _checksum(self):
        # Include the placement of each block as well as its coefficients.
        # A spooled TM slice reads one bounded array and verifies its SHA-256.
        meta = (self.kind, self.row, self.start, self.stop, self.ranges,
                self.u.shape, None if self.v is None else self.v.shape)
        crc = zlib.crc32(repr(meta).encode('ascii'))
        crc = zlib.crc32(self.columns, crc)
        crc = zlib.crc32(self.offsets, crc)
        for value in (self.u, self.v):
            if value is not None and value.nbytes:
                crc = zlib.crc32(np.ascontiguousarray(value[:]), crc)
        return crc

    @property
    def nbytes(self):
        return (self.u.nbytes + (0 if self.v is None else self.v.nbytes)
                + self.columns.nbytes + self.offsets.nbytes)

    @property
    def rank(self):
        return self.u.shape[1] if self.v is not None else None

    def values(self, rows=None, columns=None):
        """Entries for local row/column positions (all when None)."""
        # Select both axes before copying a dense partner row.
        # Empty selectors retain the original out-of-range error behavior.
        if (self.v is None and isinstance(rows, np.ndarray) and isinstance(columns, np.ndarray)
                and rows.ndim == columns.ndim == 1 and rows.size and columns.size
                and np.issubdtype(rows.dtype, np.integer)
                and np.issubdtype(columns.dtype, np.integer)):
            return self.u[np.ix_(rows, columns)]
        u = self.u if rows is None else self.u[rows]
        if self.v is None:
            return u if columns is None else u[:, columns]
        return u @ (self.v if columns is None else self.v[:, columns])

    def local_columns(self, positions):
        """Local column indices and the selected entries of sorted permuted ``positions``."""
        local, selected = [], []
        for (a, b), offset in zip(self.ranges, self.offsets):
            i, j = np.searchsorted(positions, (a, b))
            if j > i:
                local.append(positions[i:j] - a + offset)
                selected.append(np.arange(i, j))
        if not local:
            return None, None
        return np.concatenate(local), np.concatenate(selected)


class _Fetcher:
    """Exact coefficients of permuted positions, within the oracle's query cap.

    A paired oracle (``oracle.oracles``) answers one query for every
    polarization through one kernel traversal; results are lists by target.
    """
    def __init__(self, oracle, order, checkpoint, tail_rows=None):
        from ghost_backend.compressed.coefficients import PairedNativeOracle
        if type(oracle) is PairedNativeOracle:
            # Its shared primitive cache lives on the source oracles for one
            # call; concurrent queries each need their own (shallow) sources.
            import copy
            oracle = PairedNativeOracle(*(copy.copy(source) for source in oracle.oracles))
        self.oracle, self.order, self.checkpoint = oracle, order, checkpoint
        self.count = len(getattr(oracle, 'oracles', [oracle]))
        self.calls = self.entries = 0
        # Near blocks and sample chunks only query their own sorted row subset.
        # Keep error tails local instead of allocating n entries for every task.
        self.tail_rows = None if tail_rows is None else np.asarray(tail_rows, np.int64)
        self.tails = None if tail_rows is None else [np.zeros(len(self.tail_rows)) for _ in range(self.count)]

    def __call__(self, rows, cols):
        rows, cols = np.asarray(rows, np.int64), np.asarray(cols, np.int64)
        results = [np.empty((len(rows), len(cols)), complex) for _ in range(self.count)]
        if not len(rows) or not len(cols):
            return results
        width = max(1, QUERY_ENTRIES // max(1, len(cols)))
        step = max(1, QUERY_ENTRIES // max(1, min(width, len(rows))))
        for r0 in range(0, len(rows), width):
            for c0 in range(0, len(cols), step):
                self.checkpoint()
                rr, cc = rows[r0:r0+width], cols[c0:c0+step]
                answers = self.oracle.get_with_error(self.order[rr], self.order[cc])
                if self.count == 1:
                    answers = [answers]
                for index, (value, error) in enumerate(answers):
                    if value.shape != (len(rr), len(cc)) or not np.all(np.isfinite(value)):
                        raise ValueError('Oracle returned invalid coefficients.')
                    if error.shape != value.shape or not np.all(np.isfinite(error)) or np.any(error < 0):
                        raise ValueError('Oracle returned invalid coefficient error bounds.')
                    results[index][r0:r0+width, c0:c0+step] = value
                    if self.tails is not None and np.any(error):
                        np.add.at(self.tails[index], np.searchsorted(self.tail_rows, rr), np.sum(error, axis=1))
                self.calls += 1
                self.entries += len(rr)*len(cc)
        return results


def _spread(count, size):
    if size <= 0 or count <= 0:
        return np.empty(0, np.int64)
    return np.unique(np.linspace(0, size - 1, min(count, size)).round().astype(np.int64))


def _initial_count(m, start_rank):
    return min(m, max(8, int(1.25*start_rank) + 16))


def _density_sample(coordinates, order, columns, count):
    """Spread the initial cross sample over positions, keeping co-located
    trace and flux columns together where the sample budget permits.

    A cut can split a pair. Keep the original count even with singleton
    positions or an odd budget. No columns are identified in the system.
    """
    size = len(columns)
    if count >= size or count <= 0:
        return _spread(count, size)
    # Bounded scratch for gathers, coordinate sorting and group maps. The
    # temporary arrays are gone before the first coefficient query.
    with _cross_allocation(256*size + 65536):
        xy = coordinates[order[columns]]
        _, first, inverse = np.unique(xy, axis=0, return_index=True, return_inverse=True)
        groups = len(first)
        if groups == size:
            return _spread(count, size)
        # Respect tree order, independent of how unique() sorts x and y.
        take = max(1, round(count*groups/size))
        chosen = np.zeros(groups, dtype=bool)
        chosen[np.argsort(first)[_spread(take, groups)]] = True
        mask = chosen[inverse.ravel()]
        sample = np.flatnonzero(mask)
        if len(sample) < count:
            other = np.flatnonzero(~mask)
            fill = other[_spread(count-len(sample), len(other))]
            return np.sort(np.concatenate((sample, fill)))
        if len(sample) > count:
            return sample[_spread(count, len(sample))]
        return sample


def _fresh(used, count, rng):
    free = np.flatnonzero(~used)
    if not len(free):
        return np.empty(0, np.int64)
    return np.sort(rng.choice(free, min(count, len(free)), replace=False))


def _leading_columns(rows, threshold, keep=None, *, consume=False):
    """Pivoted-QR column skeleton of evaluated rows: indices with |R_kk| > threshold.

    Columns in ``keep`` (an earlier skeleton) are retained; only the part of
    the rows they do not span selects further columns.
    """
    keep = np.empty(0, np.int64) if keep is None else np.asarray(keep, np.int64)
    residual = rows
    if len(keep):
        q, _ = la.qr(rows[:, keep], mode='economic', check_finite=False)
        residual = rows - q @ (q.conj().T @ rows)
        residual[:, keep] = 0
    # Pivoting and the diagonal of R determine the skeleton. Do not
    # expand the Householder reflectors into an unused orthogonal basis.
    # Compute the input norm before allowing LAPACK to consume the stack.
    norm = float(np.max(np.linalg.norm(rows, axis=0))) if rows.size else 0.
    _, r, permutation = la.qr(residual, mode='raw', pivoting=True, check_finite=False,
                              overwrite_a=consume)
    diagonal = abs(np.diag(r))
    scale = max(float(diagonal[0]) if len(diagonal) else 0., norm)
    if not scale > 0:
        return keep
    rank = int(np.count_nonzero(diagonal > max(threshold, 1e-14*scale)))
    return np.union1d(keep, permutation[:rank]).astype(np.int64)


def _solve(matrix, rhs):
    """Minimum-norm least-squares solution (rank-revealing QR, cutoff 1e-14)."""
    if not matrix.size or not rhs.size:
        return np.zeros((matrix.shape[1], rhs.shape[1]), complex)
    return la.lstsq(matrix, rhs, cond=1e-14, lapack_driver='gelsy', check_finite=False)[0]


def _cross_allocation(count):
    """Reserve new sample workspace across concurrent assembly tasks."""
    from contextlib import nullcontext
    from ghost_backend.execution.memory_budget import current, construction_allocation
    if current() is None:
        return nullcontext()
    return construction_allocation(int(count), 'Hierarchical compression samples')


def _compress_exact_list(value, rows, columns, tail_limit):
    """Compress an already evaluated far list, or retain its exact entries."""
    m, n = value.shape
    if value.size > DIRECT_SVD_ENTRIES or min(m, n) > DIRECT_SVD_WIDTH:
        return value, None
    try:
        # Scaled input, thin factors, LAPACK workspace and detached output.
        with _cross_allocation(12*value.nbytes + 1024**2):
            scaled = value * rows[:, None]
            scaled *= columns[None, :]
            u, sigma, v = la.svd(scaled, full_matrices=False, overwrite_a=True)
            tail = np.hypot.accumulate(sigma[::-1])[::-1]
            rank = int(np.count_nonzero(tail > tail_limit))
            if rank*(m+n) < m*n:
                left = (u[:, :rank] * sigma[:rank]) / rows[:, None]
                right = v[:rank] / columns[None, :]
                return np.ascontiguousarray(left), np.ascontiguousarray(right)
    except (MemoryError, np.linalg.LinAlgError):
        # This is optional. The exact result is already available.
        pass
    return value, None


def _initial_skeleton_factor(m, n):
    # Large lists can greatly oversample a low-rank result. Start coarser only
    # there; fresh probes, tightening/backtracking and acceptance stay unchanged.
    return 8. if min(m, n) >= LARGE_LIST_MIN_DIMENSION else .5


def cross_approximation(rows, columns, shape, tolerance, start_rank, rng, max_rank=None, *,
                        submatrix=None, svd_fraction=.5, initial_rows=None, projection=None, compact=False):
    """Sampled column skeleton of implicit blocks: ``rows(I)``/``columns(J)`` evaluate them.

    ``rows`` and ``columns`` return one array per target block (polarizations
    of one paired query); ``tolerance`` is a matching sequence. A pass
    evaluates sample rows (spread, then random and the rows the skeleton
    weights most), takes one pivoted-QR column skeleton ``J`` of all targets'
    sampled rows (each scaled by its tolerance; a Gaussian sketch of the
    samples once they far exceed the skeleton) and fits every
    ``A ~ A[:, J] X`` to its sampled rows by least squares. Averaging over
    more rows than the rank keeps rounding-level noise in the coefficients
    from being interpolated into the approximation. Fresh probe rows and then
    fresh probe columns must estimate a Frobenius residual within each
    tolerance, with no probe above four times its mean share; otherwise the
    probes join the sample and the sample grows (doubling while far from the
    target). Each result is recompressed by QR/SVD (``tolerance * svd_fraction`` tail).
    Returns a list of ``(u, v)`` and the largest residual estimate relative to
    its tolerance. When supplied, ``submatrix(I, J)`` replaces ``columns(J)``
    and evaluates only the entries outside the sampled rows.
    """
    m, n = shape
    tolerance = np.atleast_1d(np.asarray(tolerance, float))
    limit = min(m, n) if max_rank is None else int(max_rank)
    unit = 1. / math.sqrt(m*n)
    sampled = np.zeros(m, bool)
    first = _spread(_initial_count(m, start_rank), m) if initial_rows is None else initial_rows
    sampled[first] = True
    index = first
    with _cross_allocation(16*len(tolerance)*len(first)*n):
        values = rows(first)
    count = len(values)
    have = np.zeros(n, bool)
    known = [dict() for _ in range(count)]
    compact = compact and all(v.dtype == np.complex128 for v in values)

    def fetch_columns(ids):
        # Only evaluate entries outside the current sampled rows. Reuse
        # their exact, scaled coefficients at the row/column intersections.
        if submatrix is None:
            return columns(ids)
        with _cross_allocation(32*count*m*len(ids) + 8*m):
            remaining = np.flatnonzero(~sampled)
            fetched = [np.empty((m, len(ids)), complex) for _ in values]
            for target, value in zip(fetched, values):
                target[index] = value[:, ids]
            if len(remaining):
                for target, part in zip(fetched, submatrix(remaining, ids)):
                    target[remaining] = part
            return fetched

    estimate = math.inf
    skeleton = None
    bases = inverses = None
    # Skeleton threshold per column of the sampled rows; it halves whenever a
    # failed pass did not add columns or nearly met the target (a skeleton
    # too coarse for the target).
    factor, previous_skeleton = _initial_skeleton_factor(m, n), -1
    for _ in range(MAX_PASSES):
        width = 0 if skeleton is None else len(skeleton)
        sketch = max(2*width, width + 64, int(1.5*start_rank) + 32)
        sample_bytes = sum(value.nbytes for value in values)
        sample_rows = sum(len(value) for value in values)
        # Scaling plus stacking copies, QR work, and the optional complex
        # Gaussian sketch. This is live incremental workspace, not retained
        # rank storage; hold the reservation until column selection finishes.
        workspace = 4*sample_bytes
        if sample_rows > 2*sketch:
            workspace += 64*sketch*sample_rows + 32*sketch*n
        with _cross_allocation(workspace):
            if compact:
                # The transposed query blocks are Fortran contiguous.
                # Normalize into one disposable stack, preserving its order.
                layout = 'F' if all(v.flags.f_contiguous for v in values) else 'C'
                stacked = np.empty((sample_rows, n), dtype=values[0].dtype, order=layout)
                for i, t in enumerate(tolerance):
                    np.divide(values[i], t, out=stacked[i*len(index):(i+1)*len(index)])
            else:
                stacked = np.vstack([value/t for value, t in zip(values, tolerance)])
            if stacked.shape[0] > 2*sketch:
                # Column selection needs the sampled rows' span, not every row.
                omega = (rng.standard_normal((sketch, stacked.shape[0])) +
                         1j*rng.standard_normal((sketch, stacked.shape[0])))/math.sqrt(2*sketch)
                stacked = omega @ stacked
            threshold = factor*unit*math.sqrt(len(index))
            if compact:
                skeleton = _leading_columns(stacked, threshold, skeleton, consume=True)
            else:
                skeleton = _leading_columns(stacked, threshold, skeleton)
            stacked = omega = None
        if len(skeleton) > limit:
            raise HMatrixRejected('Interaction list rank exceeds {}.'.format(limit))
        missing = skeleton[~have[skeleton]]
        # Bundle the independent column probes with the skeleton query.
        # None of their unsampled entries enter the fit or row selection.
        probes = _fresh(sampled, PROBES, rng)
        have[missing] = True
        probe_cols = _fresh(have, PROBES, rng) if len(probes) else np.empty(0, np.int64)
        ids = np.concatenate([missing, probe_cols])
        checks = []
        if len(ids):
            for store, fetched in zip(known, fetch_columns(ids)):
                for j, column in zip(missing, fetched.T):
                    store[int(j)] = column
                checks.append(fetched[:, len(missing):])
        bases = [np.stack([store[int(j)] for j in skeleton], axis=1) if len(skeleton) else np.empty((m, 0), complex)
                 for store in known]
        # A ~ B (B_I)^+ V_I: the least-squares fit, applied lazily (only probes
        # need it before convergence); B_P (B_I)^+ is the minimum-norm
        # solution of B_I^H T^H = B_P^H.
        inverses = [basis[index] for basis in bases]
        if len(skeleton) and np.any(~sampled):
            weight = sum(np.linalg.norm(basis/np.maximum(np.linalg.norm(basis, axis=0), 1e-300), axis=1) for basis in bases)
            weight[sampled] = -1; weight[probes] = -1
            heavy = np.argsort(-weight)[:PROBES]
            probes = np.union1d(probes, heavy[weight[heavy] > 0]).astype(np.int64)
        if not len(probes):
            estimate = 0.
            break
        probe_values = rows(probes)
        passed, ratios = True, []
        for basis, inverse, value, probe, t in zip(bases, inverses, values, probe_values, tolerance):
            transfer = _solve(inverse.conj().T, basis[probes].conj().T).conj().T if basis.shape[1] else None
            residual = probe - transfer @ value if basis.shape[1] else probe
            norms = np.linalg.norm(residual, axis=1)
            current = math.sqrt(m * float(np.mean(norms**2)))
            ratios.append(current/t)
            passed &= current <= t and float(norms.max()) <= 4*t/math.sqrt(m)
        estimate = max(ratios)
        if passed:
            if not len(probe_cols):
                break
            # Only mark probes used if the row test actually passed.
            for store, check in zip(known, checks):
                for j, column in zip(probe_cols, check.T):
                    store[int(j)] = column
            have[probe_cols] = True
            column_ratios = []
            worst = np.zeros(m)
            for basis, inverse, value, check, t in zip(bases, inverses, values, checks, tolerance):
                if basis.shape[1]:
                    check = check - basis @ _solve(inverse, value[:, probe_cols])
                column_norms = np.linalg.norm(check, axis=0)
                current = math.sqrt(n * float(np.mean(column_norms**2)))
                column_ratios.append(current/t)
                passed &= current <= t and float(column_norms.max()) <= 4*t/math.sqrt(n)
                worst += np.linalg.norm(check, axis=1)/t
            if passed:
                estimate = max(estimate, max(column_ratios))
                break
            # Rows where the probe columns disagree join the sample.
            worst[sampled] = -1; worst[probes] = -1
            extra = np.argsort(-worst)[:max(PROBES, len(index)//2)]
            extra = extra[worst[extra] > 0]
        else:
            # Far from the target the sample doubles, near it it grows by half.
            grow = len(index) if estimate > 1e3 else len(index)//2
            extra = _fresh(sampled | np.isin(np.arange(m), probes), max(PROBES, grow), rng)
        if len(skeleton) <= previous_skeleton or 1 < estimate < 100 and 2*len(skeleton) < len(index):
            # A residual within two decades of the target lacks a few weak
            # skeleton columns rather than sample rows.
            factor = max(factor/2, 1/16)
        previous_skeleton = len(skeleton)
        if compact:
            # The column dictionary suffices for rebuilding the next basis.
            # Loop variables would otherwise keep the current arrays alive.
            bases = inverses = basis = inverse = value = None
            checks = check = column = fetched = store = None
            added = probe = residual = transfer = None
        sampled[probes] = True
        add = extra[~sampled[extra]]
        sampled[add] = True
        with _cross_allocation(16*count*n*(len(index)+len(probes)+2*len(add))):
            added = rows(add) if len(add) else [None]*count
            index = np.r_[index, probes, add].astype(np.int64)
            values = [np.vstack([x for x in (value, probe, more) if x is not None])
                      for value, probe, more in zip(values, probe_values, added)]
    else:
        raise HMatrixRejected('Cross approximation did not converge in {} passes.'.format(MAX_PASSES))
    if compact:
        # Keep only the least-squares inputs through projection and SVD.
        known.clear()
        checks = check = column = fetched = store = None
        added = probe_values = probe = residual = transfer = None
    result = []
    for basis, inverse, value, t in zip(bases, inverses, values, tolerance):
        coeff = _solve(inverse, value)
        if projection is not None:
            # The cross approximation acts on the transposed list. Form
            # its action before QR/SVD, unscaling and block construction.
            vector, expected = projection
            expected.append(basis @ (coeff @ vector))
        result.append(recompress(basis, coeff, t*svd_fraction))
        del coeff
    return result, estimate


def recompress(u, v, tolerance):
    """Truncated SVD of ``u @ v`` through two QR factorizations (Frobenius tail <= tolerance)."""
    if not u.shape[1]:
        return u, v
    qu, ru = la.qr(u, mode='economic', check_finite=False)
    qv, rv = la.qr(v.conj().T, mode='economic', check_finite=False)
    w, s, zh = la.svd(ru @ rv.conj().T, full_matrices=False, check_finite=False)
    tail = np.sqrt(np.cumsum((s**2)[::-1])[::-1])
    keep = int(np.count_nonzero(tail > tolerance))
    return np.ascontiguousarray(qu @ (w[:, :keep] * s[:keep])), np.ascontiguousarray(zh[:keep] @ qv.conj().T)


def _run(tasks, consume, checkpoint):
    """Consume task results in order, retaining at most one per worker.

    Tasks receive a cooperative checkpoint and own their random streams. The
    caller consumes and admits results before submitting replacement work, so neither
    scheduling nor the worker count changes sampling or accumulation order.
    Failure stops sibling queries at their next checkpoint and joins workers
    before their owners can release oracle resources.
    """
    from ghost_backend.compressed.operator import _thread_budget
    from ghost_backend.execution.options import single_thread_blas, cpu_allocation_scope
    budget = _thread_budget()
    workers = min(budget, len(tasks))
    if not workers:
        return
    from concurrent.futures import CancelledError, wait
    from collections import deque
    from threading import Event
    import contextvars
    stopped = Event()
    def check():
        if stopped.is_set():
            raise CancelledError('Hierarchical assembly stopped.')
        checkpoint()
    # Fewer tasks than CPUs (the coarsest interaction lists): each task's
    # coefficient queries use the remaining CPUs for their own tiles.
    share = max(1, budget // workers)
    def run(task):
        with cpu_allocation_scope(share):
            check()
            return task(check)
    if workers < 2:
        for index, task in enumerate(tasks):
            result = run(task)
            check()
            consume(index, result)
            del result
        return
    with single_thread_blas(), ThreadPoolExecutor(max_workers=workers, thread_name_prefix='ghost-hmatrix') as pool:
        pending = deque()
        following = iter(enumerate(tasks))
        def submit():
            item = next(following, None)
            if item is not None:
                index, task = item
                check()
                pending.append((index, pool.submit(contextvars.copy_context().run, run, task)))
        try:
            for _ in range(workers):
                submit()
            while pending:
                index, future = pending.popleft()
                while not future.done():
                    check()
                    wait((future,), timeout=.05)
                check()
                result = future.result()
                consume(index, result)
                del result, future
                submit()
        finally:
            stopped.set()
            for _, future in pending:
                future.cancel()


class _Ledger:
    """Retained bytes of operators built together, against one storage cap."""
    def __init__(self, budget):
        self.budget, self.bytes = budget, 0

    def reserve(self, count):
        updated = self.bytes + int(count)
        if updated > self.budget:
            raise MemoryError('Hierarchical operator exceeded its retained-storage cap.')
        self.bytes = updated


def _fit_multiplier(peaks):
    """Protect weak test or source directions without loosening any target."""
    largest = float(peaks.max())
    if largest == 0.:
        return np.ones_like(peaks)
    # Unit weight down to 1/4 of peak. Cap at eight below 1/256
    # so a locally zero direction cannot dominate a far-list fit.
    floor = max(largest / 256., np.finfo(float).tiny)
    return np.clip(.5 * np.sqrt(largest / np.maximum(peaks, floor)), 1., 8.)


def _fit_scales(target):
    """Additional weights apply only during approximation, never validation."""
    rows, cols = target.compression_rows, target.compression_columns
    protect = getattr(target, '_protect_rows', False) and not target.tree.weighted
    if not (target.tree.weighted or protect):
        return rows, cols

    row_peak, col_peak = np.zeros(target.n), np.zeros(target.n)
    for block in target.near:
        columns = block.columns
        step = max(1, VALIDATION_CHUNK_BYTES // (8 * len(columns)))
        for start in range(0, block.stop - block.start, step):
            target.checkpoint()
            magnitude = np.abs(block.u[start:start+step])
            section = slice(block.start + start, block.start + start + len(magnitude))
            magnitude *= cols[None, columns]
            magnitude *= rows[section, None]
            row_peak[section] = np.maximum(row_peak[section], magnitude.max(axis=1))
            if not protect:
                col_peak[columns] = np.maximum(col_peak[columns], magnitude.max(axis=0))
            del magnitude
    if protect:
        # Amplify only during the nested or sampled fit. Cap the dynamic range and
        # leave unobserved rows and the physical operator untouched.
        weights = np.ones_like(row_peak)
        positive = row_peak > 0
        maximum = row_peak.max()
        if maximum > 0:
            weights[positive] = maximum / np.maximum(row_peak[positive], maximum / 512.)
        return rows * weights, cols
    return rows * _fit_multiplier(row_peak), cols * _fit_multiplier(col_peak)


def _multiple_transmitting_interfaces(layout):
    interfaces = (layout or {}).get('ifaces', ())
    return len(interfaces) > 1 and all(min(i['r_m'], i['r_p']) >= 0 for i in interfaces)


def _multi_transmission(layout):
    """Other PEC boundaries do not eliminate the weak internal equations."""
    interfaces = (layout or {}).get('ifaces', ())
    return sum(min(i['r_m'], i['r_p']) >= 0 for i in interfaces) >= 2


def _paired_densities(targets):
    return (targets[0].tree.experiment == 'weighted'
            and all(_multiple_transmitting_interfaces(getattr(t.oracle, 'layout', None))
                    for t in targets))


def _truncation_fraction(targets):
    """Final SVD allowance as a fraction of the original list tolerance."""
    layouts = [getattr(t.oracle, 'layout', None) or {} for t in targets]
    if any(layout.get('combined_junctions') for layout in layouts):
        return .05
    return .05 if _paired_densities(targets) else .5


def _verify_list_action(row, vector, expected, scales, limit):
    """Compare an assembled factor pair to a unit-vector projection of its input."""
    rows, cols = scales
    left = vector * rows[row.start:row.stop]
    action = ((left @ row.u) @ row.v) * cols[row.columns]
    # Unit vector, so the Euclidean norm of this discrepancy is bounded
    # by the discarded Frobenius tail in exact arithmetic. Allow additional
    # rounding in the two differently associated matrix products.
    allowance = 32 * np.finfo(float).eps * max(len(left), row.rank, 1)
    bound = limit + allowance * np.linalg.norm(expected)
    error = np.linalg.norm(action - expected)
    if not np.isfinite(error) or not np.isfinite(bound) or error > bound:
        raise HMatrixRejected('Far-list projection differs from the pre-compression fit.')


@timed_stage('hmatrix_assembly')
def _assemble(oracle, targets):
    """Fill ``targets`` (one per polarization of ``oracle``) from shared queries."""
    from ghost_backend.execution.options import hmatrix_compact_sampling, hmatrix_projection_check
    verify = hmatrix_projection_check()
    compact_sampling = hmatrix_compact_sampling()
    first = targets[0]
    tree, order, n, checkpoint = first.tree, first.order, first.n, first.checkpoint
    far, near = tree.partition(first.eta)
    from ghost_backend.compressed import nested
    try:
        # Proxy expansion does not implement the optional cross-fit
        # projection. Preserve the requested verification from the outset.
        if verify:
            raise nested.Unsupported('projection requested')
        plan = nested.Plan(oracle, targets)
        far, near = plan.far, plan.near
    except nested.Unsupported:
        plan = None
    statistics = dict(queries=0, coefficients=0)
    def count(queries):
        calls, entries = queries
        statistics['queries'] += calls; statistics['coefficients'] += entries
    for target in targets:
        target.near, target.far, target.dense_far = [], [], []
        target.dense_far_rows = target.direct_svd_lists = 0
        # A tighter rebuild changes both the operator and its equilibration.
        target._sheet_scaling = None
        target._protect_rows = (_multi_transmission(
            getattr(target.oracle, 'layout', None)))
        if target._protect_rows or getattr(target.oracle, 'kind', None) == 'sheet_dielectric':
            target._reserve(SHEET_SCALING_BYTES_PER_DOF*n)
        # Count all persistent numeric geometry, near-tail and norm vectors.
        # Tree order/position alias the operator's fields and are counted once.
        target._reserve(target.coordinates.nbytes + target.radius.nbytes
                        + sum(a.nbytes for a in vars(target.tree).values() if isinstance(a, np.ndarray))
                        + 64*n)
    # Inadmissible blocks: exact coefficients, one query set per row cluster.
    plans = []
    for k in sorted(near, key=lambda c: tree.start[c]):
        a, b = int(tree.start[k]), int(tree.stop[k])
        ranges = _ranges(tree, near[k])
        columns = _range_ids(ranges)
        for target in targets:
            target._reserve(16*(b - a)*len(columns) + 8*len(columns) + 8*(len(ranges) + 1))
        plans.append((k, a, b, ranges, columns))
    def exact(plan, check):
        k, a, b, ranges, columns = plan
        rows = np.arange(a, b)
        fetch = _Fetcher(oracle, order, check, tail_rows=rows)
        values = fetch(rows, columns)
        blocks = [BlockRow(k, a, b, ranges, value, None, 0) for value in values]
        return blocks, fetch.tails, (fetch.calls, fetch.entries)
    for target in targets:
        target.near_tail = np.zeros(n)
    partner_spool = getattr(oracle, 'partner_spool', None)
    def store_near(index, result):
        blocks, tails, queries = result
        for target, block, tail in zip(targets, blocks, tails):
            target.near.append(block)
            target.near_tail[block.start:block.stop] += tail
        if partner_spool is not None:
            partner_spool.store_near(targets[1].near[-1])
        count(queries)
    _run([lambda check, p=p: exact(p, check) for p in plans], store_near, checkpoint)
    near_entries = statistics['coefficients']
    # Operator scales from exact sample rows, with capped leaf coverage recorded.
    _sample(oracle, targets, count)
    scales = [target.compression_norm for target in targets]
    if not all(scale > 0 for scale in scales):
        raise HMatrixRejected('Sampled operator rows vanish.')
    # Interaction lists, finest level first; a level's rank guess comes from
    # the finer one, so every list's inputs are fixed in advance.
    # Combined exterior junctions mix strongly imbalanced trace and flux
    # equations. Preserve weaker singular directions before unscaling,
    # without forcing the cross fit below the quadrature noise floor.
    rescue = plan is None and all(t._protect_rows for t in targets)
    svd_fraction = .05 if rescue else _truncation_fraction(targets)
    paired_densities = rescue or _paired_densities(targets)
    for target in targets:
        target.svd_fraction = svd_fraction
        target.paired_density_sampling = paired_densities
    fit_scales = [_fit_scales(target) for target in targets] if far else []
    if plan is not None and far:
        nested.fill(plan, oracle, targets, scales, fit_scales, svd_fraction, count, partner_spool)
        far = {}
    levels = sorted({int(tree.level[k]) for k in far}, reverse=True)
    previous, finer = int(16*first.density), None
    for level in levels:
        checkpoint()
        lists = sorted((k for k in far if tree.level[k] == level), key=lambda c: tree.start[c])
        def compress(k, check, guess=previous):
            if not verify:
                return fit(k, check, guess)
            m = int(tree.stop[k] - tree.start[k])
            w = sum(tree.size(j) for j in far[k])
            # One expected action per target, two products and residual
            # buffers per worker. No matrix or oracle query is added.
            with _cross_allocation(16 * (8 + len(targets)) * (m + w)):
                draw = np.random.default_rng((first.seed, int(k), 78237))
                # Independent phases avoid the frequent exact cancellations
                # of a short, discrete phase alphabet.
                vector = np.exp(2j * np.pi * draw.random(m)) / math.sqrt(m)
                return fit(k, check, guess, (vector, []))

        def fit(k, check, guess, projection=None):
            a, b = int(tree.start[k]), int(tree.stop[k])
            ranges = _ranges(tree, far[k])
            columns = _range_ids(ranges)
            m, w = b - a, len(columns)
            # Mean row-sum error tolerance*scale: Frobenius tolerance*scale*sqrt(m/w).
            # Spend 75% of the usual error budget on lists containing a
            # partner beyond the original strong admissibility criterion.
            extended = any(min(tree.diameter[k], tree.diameter[j]) > tree.distance(k, j) for j in far[k])
            weight = math.sqrt(m / w) * (.75 if extended else 1.)
            targets_tolerance = [target.tolerance*scale*weight*(.1 if rescue else 1.) for target, scale in zip(targets, scales)]
            fetch = _Fetcher(oracle, order, check)
            if m*w <= DENSE_LIST_ENTRIES and guess*(m + w) >= DENSE_LIST_FRACTION*m*w:
                # Preserve the one-query shortcut and keep it out of rank
                # calibration, even when the measured rank saves storage.
                dense = fetch(np.arange(a, b), columns)
                result = []
                for (row_scale, col_scale), value, tol in zip(fit_scales, dense, targets_tolerance):
                    if projection is not None:
                        vector, expected = projection
                        expected.append(((vector * row_scale[a:b]) @ value) * col_scale[columns])
                    u, v = _compress_exact_list(value, row_scale[a:b],
                                                col_scale[columns], svd_fraction*tol)
                    result.append(BlockRow(k, a, b, ranges, u, v, 1 if v is not None else 2))
                if projection is not None:
                    for row, ref, scales0, tol in zip(result, expected, fit_scales, targets_tolerance):
                        if row.v is not None:
                            _verify_list_action(row, vector, ref, scales0, svd_fraction*tol)
                return result, None, (fetch.calls, fetch.entries)
            rng = np.random.default_rng((first.seed, int(k)))
            # Partner lists are wider than their rows: sample (cheap) columns
            # and keep a skeleton of (long) rows, i.e. compress the transpose,
            # so long rows are evaluated about once per rank.
            def normalized(rows, cols):
                values = fetch(rows, cols)
                for (row_scale, col_scale), value in zip(fit_scales, values):
                    value *= row_scale[rows, None]
                    value *= col_scale[None, cols]
                return [value.T for value in values]
            # The fit is transposed. Its sampled rows are source columns.
            initial = (_density_sample(first.coordinates, order, columns,
                                       _initial_count(w, guess)) if paired_densities else None)
            # Pairing can halve the number of distinct spatial sites in the
            # initial sample. Require a tighter cross fit before accepting
            # the interpolation, keeping the absolute SVD tail unchanged.
            fit_fraction = .5 if paired_densities else 1.
            fit_tolerances = ([fit_fraction*t for t in targets_tolerance] if paired_densities
                              else targets_tolerance)
            factors, _ = cross_approximation(lambda c: normalized(np.arange(a, b), columns[c]),
                                             None, (w, m), fit_tolerances, guess, rng,
                                             submatrix=lambda c, r: normalized(a + r, columns[c]),
                                             svd_fraction=svd_fraction/fit_fraction,
                                             initial_rows=initial, projection=projection,
                                             compact=compact_sampling)
            result, ranks, dense = [], [], None
            for (row_scale, col_scale), (vt, ut) in zip(fit_scales, factors):
                u, v = np.ascontiguousarray(ut.T), np.ascontiguousarray(vt.T)
                u /= row_scale[a:b, None]
                v /= col_scale[None, columns]
                ranks.append(u.shape[1])
                if u.shape[1]*(m + w) >= m*w:
                    # No storage gain: keep the exact coefficients instead.
                    if dense is None:
                        dense = fetch(np.arange(a, b), columns)
                    u, v = dense[len(result)], None
                result.append(BlockRow(k, a, b, ranges, u, v, 1 if v is not None else 2))
            if projection is not None:
                vector, expected = projection
                for row, ref, scales0, tol in zip(result, expected, fit_scales, targets_tolerance):
                    if row.v is not None:
                        _verify_list_action(row, vector, ref, scales0, svd_fraction*tol)
            return result, max(ranks), (fetch.calls, fetch.entries)
        # A spread pilot wave calibrates the guess for the rest of the level.
        pilot = sorted(set(lists[::max(1, len(lists)//PILOT_LISTS)][:PILOT_LISTS]))
        rest = [k for k in lists if k not in set(pilot)]
        results, ranks = {}, {}
        def store_far(k, result):
            rows, rank, queries = result
            # Paired operators share one ledger: admit the complete result
            # atomically before retaining it or dispatching replacement work.
            sizes = [row.nbytes for row in rows]
            first.ledger.reserve(sum(sizes))
            for target, size in zip(targets, sizes):
                target.bytes += size
            if partner_spool is not None:
                partner_spool.store_far(rows[1])
            results[k], ranks[k] = rows, rank
            count(queries)
        _run([lambda check, k=k: compress(k, check) for k in pilot],
             lambda index, result: store_far(pilot[index], result), checkpoint)
        measured = [rank for rank in ranks.values() if rank is not None]
        guess = int(1.1*max(measured)) + 8 if measured else previous
        _run([lambda check, k=k: compress(k, check, guess) for k in rest],
             lambda index, result: store_far(rest[index], result), checkpoint)
        rank_max = max((rank for rank in ranks.values() if rank is not None), default=None)
        for k in lists:
            for target, row in zip(targets, results.pop(k)):
                if row.v is None:
                    target.dense_far_rows += 1
                elif ranks[k] is None:
                    target.direct_svd_lists += 1
                (target.far if row.v is not None else target.dense_far).append(row)
        # Ranks grow by a level-dependent factor toward the root (about 1.1
        # where clusters are electrically small, 2 to 3 at high frequency).
        if rank_max is not None:
            growth = max(1., min(3., rank_max/finer)) if finer else 1.5
            previous, finer = int(growth*rank_max) + 8, max(rank_max, 1)
    for target in targets:
        # Check worker results before building indexes or accepting samples.
        target._block_layout = target._layout()
        target._verify_blocks('during assembly')
        target.projection_check = verify
        target.compact_sampling = compact_sampling
        target._index()
        target._norms()
        target._validate()
        target.calibration_error = target.sampled_row_error
        target.scaled_calibration_error = target.scaled_sampled_row_error
    # Keep the fit reproducible. Draw the independent acceptance sample only
    # after compression, reusing the calibration buffers under the same cap.
    if len(first.sample_rows) < n:
        _sample(oracle, targets, count, validation=True)
        for target in targets:
            target._validate()
    for target in targets:
        target.fetch_calls, target.fetch_entries = statistics['queries'], statistics['coefficients']
        target.shared_query_targets = len(targets)
        target._evidence(near_entries)


VALIDATION_CHUNK_BYTES = 8 * 1024**2


def _sample_row_norm(values, checkpoint):
    result = np.empty(len(values))
    step = max(1, VALIDATION_CHUNK_BYTES // max(1, values.shape[1]*values.dtype.itemsize))
    for start in range(0, len(values), step):
        checkpoint()
        result[start:start+step] = np.sum(abs(values[start:start+step]), axis=1)
    return result


def _validation_rows(tree, total, rng):
    """One random row per leaf, thinning by contiguous leaf strata if capped."""
    leaves = np.flatnonzero(tree.left < 0)
    # Even under the cap every leaf has a chance. Avoid deterministic gaps
    # from always selecting the same subset of leaves on large systems.
    edges = np.linspace(0, len(leaves), min(total, len(leaves))+1, dtype=np.int64)
    chosen = leaves[rng.integers(edges[:-1], edges[1:])]
    rows = rng.integers(tree.start[chosen], tree.stop[chosen])
    n = int(tree.stop[0])
    if total > len(rows):
        occupied = np.zeros(n, bool)
        occupied[rows] = True
        rows = np.r_[rows, _fresh(occupied, total-len(rows), rng)]
    return np.sort(rows)


def _sample(oracle, targets, count, *, validation=False):
    first = targets[0]
    tree, n = first.tree, first.n
    leaves = np.flatnonzero(tree.left < 0)
    if validation:
        seed = secrets.randbits(63)
        rows = _validation_rows(tree, len(first.sample_rows), np.random.default_rng(seed))
    else:
        total = max(1, min(max(SAMPLE_MIN_ROWS, len(leaves)), SAMPLE_BYTES // (16*n), n))
        middle = ((tree.start[leaves] + tree.stop[leaves])//2).astype(np.int64)
        middle = middle[_spread(total, len(middle))] if len(middle) > total else middle
        used = np.zeros(n, bool); used[middle] = True
        rows = np.sort(np.r_[middle, _fresh(used, total - len(middle), first.rng)]).astype(np.int64)
        seed = None
    covered = len(np.unique(np.searchsorted(tree.stop[leaves], rows, side='right')))
    for target in targets:
        if not validation:
            # Row ids, exact coefficients, tails, norms and measured row errors.
            target._reserve(16*len(rows)*n + 40*len(rows))
            target.sample_values = np.empty((len(rows), n), complex)
            target.sample_tail = np.zeros(len(rows))
        target.sample_rows = rows
        target.validation_seed = seed
        target.sample_leaf_count, target.sampled_leaf_count = len(leaves), covered
    step = max(1, QUERY_ENTRIES // n)
    def part(start, check):
        chunk = rows[start:start + step]
        fetch = _Fetcher(oracle, first.order, check, tail_rows=chunk)
        values = fetch(chunk, np.arange(n))
        return values, fetch.tails, (fetch.calls, fetch.entries)
    starts = list(range(0, len(rows), step))
    def store_sample(index, result):
        start = starts[index]
        values, tails, queries = result
        for target, value, tail in zip(targets, values, tails):
            target.sample_values[start:start + step] = value
            target.sample_tail[start:start + step] = tail
        count(queries)
    _run([lambda check, s=s: part(s, check) for s in starts], store_sample, first.checkpoint)
    for target in targets:
        target.sample_norm = _sample_row_norm(target.sample_values, target.checkpoint) + target.sample_tail
        if validation:
            continue  # Keep the original calibration scale for both gates.
        normalized = np.empty(len(rows))
        step = max(1, VALIDATION_CHUNK_BYTES // max(1, 16*n))
        for start in range(0, len(rows), step):
            target.checkpoint()
            block = abs(target.sample_values[start:start+step])
            block *= target.compression_columns[None, :]
            normalized[start:start+step] = (block.sum(axis=1)
                + target.sample_tail[start:start+step]*target.compression_columns.max())*target.compression_rows[rows[start:start+step]]
        target.compression_norm = float(normalized.max())


# Forecast ranks (calibration: PEC, coated and airfoil systems at 10 GHz,
# NUMERICAL_METHODS.md): an interaction list of a cluster of electrical
# diameter kD needs about 12 + 0.21 kD terms per distinct coincident density,
# the inverse's off-diagonal blocks about 0.25 kD at the root (where a closed
# body's halves face each other) and 0.09 kD below it (kD of the
# bounding-box diagonal). The forecast adds margins.
FORECAST_RANK_BASE = 16
FORECAST_RANK_SLOPE = .3
FORECAST_INVERSE_BASE = 32
FORECAST_INVERSE_SLOPE = (.3, .12)
# Coefficients evaluated per retained far coefficient (samples and probes).
FORECAST_FETCH_RATIO = 1.8


def forecast_storage(coordinates, radius, wavenumber, leaf=None, eta=ETA):
    """Retained bytes and coefficient work of the operator and its inverse, from geometry only.

    The cluster tree and interaction lists are those assembly would build;
    ranks follow the calibrated model above (electrical cluster size times
    the number of densities sharing a point), so no coefficient is evaluated.
    """
    coordinates = np.asarray(coordinates, float)
    n = len(coordinates)
    radius = np.zeros(n) if radius is None else np.asarray(radius, float)
    tree = ClusterTree(coordinates, radius, leaf_size(coordinates) if leaf is None else leaf)
    far, near = tree.partition(eta)
    density = multiplicity(coordinates)
    k = abs(complex(wavenumber))
    near_entries = sum(tree.size(a)*sum(tree.size(b) for b in partners) for a, partners in near.items())
    far_entries, top_lists = 0, []
    for a, partners in far.items():
        m = tree.size(a); w = sum(tree.size(b) for b in partners)
        rank = min(m, w, int(math.ceil(density*(FORECAST_RANK_BASE + FORECAST_RANK_SLOPE*k*tree.diameter[a]))))
        far_entries += min(rank*(m + w), m*w)
        top_lists.append((rank*(m + w), m, w, rank))
    samples = max(1, min(max(SAMPLE_MIN_ROWS, int(np.count_nonzero(tree.left < 0))), SAMPLE_BYTES // (16*n), n))
    lists = list(near.items()) + list(far.items())
    metadata = (coordinates.nbytes + radius.nbytes
                + sum(a.nbytes for a in vars(tree).values() if isinstance(a, np.ndarray))
                + 64*n + 32*samples)
    metadata += sum(8*sum(tree.size(b) for b in partners) + 8*(len(partners) + 1)
                    for _, partners in lists)
    metadata += 16*(len(lists) + len({int(a) for a, _ in lists}))
    operator = 16*(near_entries + far_entries + samples*n) + metadata
    # Inverse (compressed.inverse tree): per node v12, v21, e1, e2 and a
    # 2r Woodbury LU; leaves keep LU factors of their diagonal blocks.
    peak = 0
    inverse_rank = 0
    def inverse_storage(c):
        nonlocal peak, inverse_rank
        size = tree.size(c)
        if tree.leaf(c):
            return 16*size*size + 8*size
        slope = FORECAST_INVERSE_SLOPE[0 if c == 0 else 1]
        rank = min(size//2, int(math.ceil(density*(FORECAST_INVERSE_BASE + slope*k*tree.diameter[c]))))
        inverse_rank = max(inverse_rank, rank)
        retained = 32*size*rank + 16*(2*rank)**2 + 8*2*rank
        # Construction also holds u12/u21 and the range sampler's workspace.
        peak = max(peak, 48*size*rank)
        retained += inverse_storage(tree.left[c]) + inverse_storage(tree.right[c])
        if size <= DENSE_FALLBACK_LIMIT:
            retained = max(retained, 16*size*size + 8*size)
            peak = max(peak, 64*size*size + 8*size + 1024**2)
        return retained
    inverse = inverse_storage(0)
    top_lists.sort(reverse=True)
    from ghost_backend.compressed.operator import _thread_budget
    threads = max(1, _thread_budget())
    # Concurrent list compressions hold samples, skeleton rows and fits.
    workspaces, samples_work = [], []
    for _, m, w, rank in top_lists:
        # Assembly compresses the transpose (w by m). Price the initial
        # sample copies as well as retained-rank fits. Adaptive sample growth
        # is admitted separately from actual array sizes at runtime.
        rows = min(w, max(8, int(1.25*rank)+16))
        sample_work = 64*rows*m
        samples_work.append(sample_work)
        workspaces.append(max(64*(m+w)*rank, sample_work))
    workspace = sum(sorted(workspaces, reverse=True)[:threads])
    if tree.weighted and far:
        # Fit scales persist across far lists. The earlier serial scan
        # uses bounded real-valued chunks, extrema and index gathers.
        workspace = max(workspace + 16*n, VALIDATION_CHUNK_BYTES + 64*n)
    return dict(method='hmatrix_model', operator_bytes=int(operator), operator_allowance_bytes=int(operator),
                inverse_bytes=int(inverse), inverse_peak_bytes=int(inverse + peak), assembly_workspace_bytes=int(workspace),
                assembly_sample_workspace_bytes=int(sum(sorted(samples_work, reverse=True)[:threads])),
                adaptive_sample_growth_admitted=True,
                # The validation draw reuses storage but costs another query pass.
                coefficients=int(near_entries + (2 if samples < n else 1)*samples*n
                                 + FORECAST_FETCH_RATIO*far_entries),
                retained_entries=int(near_entries + far_entries), inverse_rank=int(inverse_rank),
                density_multiplicity=float(density), wavenumber=float(k),
                sampled=False, samples=0, hmatrix=True)


def build_pair(oracle, coordinates, radius=None, **options):
    """Hierarchical operators of both polarizations of a paired oracle, one traversal."""
    sources = list(oracle.oracles)
    ledger = _Ledger(options.pop('budget', 512*1024**2))
    targets = [HMatrixOperator(source, coordinates, radius, assemble=False, ledger=ledger, **options)
               for source in sources]
    _assemble(oracle, targets)
    from . import sharing
    if sharing.prepare(oracle,targets):
        sharing.finish(*targets,late=True)
    return targets


def fit_tolerance(oracle):
    """Initial approximation target. Never change the solve or validation limits."""
    from ghost_backend.execution.options import environment_value, hmatrix_experiment
    mode = environment_value('GHOST_HMATRIX_COATING_ACCURACY', 'standard').strip().lower()
    if mode not in ('', 'standard', 'tight'):
        raise ValueError('GHOST_HMATRIX_COATING_ACCURACY must be standard or tight.')
    layout = getattr(oracle, 'layout', None)
    # Unweighted fits across several transmitting interfaces can lose
    # weak trace equations even with accurate fields. A single interface
    # and conductor boundaries keep their existing tolerance policy.
    if layout and hmatrix_experiment() == 'contact':
        if _multiple_transmitting_interfaces(layout):
            return min(1e-13, TOLERANCE)
    if layout and mode == 'tight':
        for interface in layout['ifaces']:
            low, high = sorted((interface['r_m'], interface['r_p']))
            if low < 0 < high and not layout['region_props'][high]['has_incident']:
                return min(1e-13, TOLERANCE)
    return TOLERANCE


def _index_signature(values):
    """Fingerprint an integer index without retaining a copy of its contents."""
    return values.shape, values.dtype.str, zlib.crc32(np.ascontiguousarray(values))


class HMatrixOperator:
    """Hierarchical operator with the compressed backend's operator interface."""
    compressed_operator = True

    def __init__(self, oracle, coordinates, radius=None, leaf=None, eta=ETA, tolerance=None,
                 budget=512*1024**2, checkpoint=None, seed=20261017, assemble=True, ledger=None):
        coordinates = np.asarray(coordinates, float)
        if oracle.n <= 0 or coordinates.ndim != 2 or coordinates.shape[0] != oracle.n or not np.all(np.isfinite(coordinates)):
            raise ValueError('Coordinates must be finite and match the nonempty system.')
        if tolerance is None:
            tolerance = fit_tolerance(oracle)
        if not np.isfinite(tolerance) or not 0 < tolerance < 1 or not np.isfinite(budget) or budget <= 0:
            raise ValueError('Invalid tolerance or storage budget.')
        self.n = int(oracle.n); self.shape = (self.n, self.n)
        self.coordinates = coordinates.copy()
        self.checkpoint = checkpoint or (lambda: None)
        self.density = multiplicity(coordinates)
        self.leaf = leaf_size(coordinates) if leaf is None else int(leaf)
        self.eta, self.tolerance = float(eta), float(tolerance)
        self.ledger = ledger or _Ledger(budget)
        self.budget = self.ledger.budget
        self.radius = np.zeros(self.n) if radius is None else np.array(radius, float, copy=True)
        self.tree = ClusterTree(self.coordinates, self.radius, self.leaf)
        self.order, self.position = self.tree.order, self.tree.position
        # These maps drive coefficient queries as well as products. Record
        # them before assembly and keep this baseline across rebuilds.
        self._permutation = self._permutation_signature()
        self.seed = int(seed)
        self.rng = np.random.default_rng(seed)
        self.reserved_partner_bytes = 0
        self.entries = self.calls = self.max_entries = 0
        self.oracle = oracle
        from ghost_backend.compressed.scaling import compression_scales
        row_scale, column_scale, self.compression_scaling = compression_scales(oracle)
        self.compression_rows = row_scale[self.order]
        self.compression_columns = column_scale[self.order]
        self.bytes = 0
        from ghost_backend.execution.memory_budget import register
        register(self)
        if assemble:
            _assemble(oracle, [self])

    # ---- assembly ---------------------------------------------------------
    def _reserve(self, count):
        self.ledger.reserve(count)
        self.bytes += int(count)

    def _permutation_signature(self):
        return _index_signature(self.order), _index_signature(self.position)

    def _layout(self):
        # A product must reference the same objects whose payloads we check.
        # Store ids rather than holding old blocks alive through a rebuild.
        return tuple(tuple((id(row), row.checksum) for row in group)
                     for group in (self.near, self.dense_far, self.far))

    def _product_signature(self):
        # _passes, _within and _get_positions have distinct access paths.
        # Membership is ordered, including the boundaries between clusters.
        groups = tuple((key, tuple(map(id, rows))) for key, rows in self.groups.items())
        ranges = tuple((key, _index_signature(starts), _index_signature(stops), tuple(map(id, rows)))
                       for key, (starts, stops, rows) in self.group_index.items())
        levels = tuple((_index_signature(starts), _index_signature(stops),
                        tuple(tuple(map(id, rows)) for rows in members))
                       for starts, stops, members in self.levels)
        return groups, ranges, levels

    def verify_integrity(self, stage):
        if self._product_signature() != self._product_layout:
            raise OperatorIntegrityError(f'Hierarchical product layout changed {stage}.')
        self._verify_blocks(stage)

    def _verify_blocks(self, stage):
        if self._permutation_signature() != self._permutation:
            raise OperatorIntegrityError(f'Hierarchical permutation layout changed {stage}.')
        if self._layout() != self._block_layout:
            raise OperatorIntegrityError(f'Hierarchical block layout changed {stage}.')
        for kind, group in (('near', self.near), ('dense far', self.dense_far),
                            ('low-rank', self.far)):
            for row in group:
                self.checkpoint()
                if row._checksum() != row.checksum:
                    raise OperatorIntegrityError(
                        f'Hierarchical {kind} block {row.row} changed {stage}.')

    def _evidence(self, near_entries):
        far_bytes = sum(row.nbytes for row in self.far); near_bytes = sum(row.nbytes for row in self.near + self.dense_far)
        far_ranks = [row.rank for row in self.far]
        self.evidence = dict(operator='hmatrix', projection_check=self.projection_check, unknowns=self.n, leaf=self.leaf, eta=self.eta,
            experiment=self.tree.experiment, paired_density_sampling=self.paired_density_sampling,
            compact_sampling=self.compact_sampling,
            tolerance=self.tolerance, compression_scaling=self.compression_scaling,
            scaled_sampled_row_error=self.scaled_sampled_row_error, retained_bytes=self.bytes, storage_budget=self.budget,
            near_bytes=near_bytes, far_bytes=far_bytes, dense_equivalent_bytes=16*self.n**2,
            extended_cluster_limit=EXTENDED_CLUSTER_LIMIT,
            near_rows=len(self.near), interaction_lists=len(self.far), dense_interaction_lists=self.dense_far_rows,
            direct_svd_lists=self.direct_svd_lists, svd_fraction=self.svd_fraction,
            max_rank=max(far_ranks or [0]), mean_rank=float(np.mean(far_ranks)) if far_ranks else 0.,
            geometry_queries=self.fetch_calls, geometry_coefficients=self.fetch_entries,
            shared_query_targets=self.shared_query_targets,
            near_coefficients=near_entries, coefficient_fraction=self.fetch_entries/float(self.n)**2,
            calibration_row_error=self.calibration_error, scaled_calibration_row_error=self.scaled_calibration_error,
            sampled_rows=len(self.sample_rows), sampled_row_error=self.sampled_row_error,
            validation_sampling='all' if self.validation_seed is None else 'stratified_random',
            validation_seed=self.validation_seed, sampled_row_fraction=len(self.sample_rows)/self.n,
            uniform_single_row_miss_probability=1.-len(self.sample_rows)/self.n,
            # Compatibility field for readers of older run reports.
            far_factor_integrity='crc32_before_factorization',
            block_integrity='crc32_worker_assembly_factorization_release',
            layout_integrity='crc32_indices_ordered_block_identity',
            max_sampled_relative_row_error=float(self.relative_row_errors.max()),
            sampled_relative_row_exceedances=int(np.count_nonzero(self.relative_row_errors > OPERATOR_ERROR_LIMIT)),
            sampled_relative_row_errors={int(i): float(e) for i, e in
                                         zip(self.order[self.sample_rows], self.relative_row_errors)},
            sample_leaf_count=self.sample_leaf_count, sampled_leaf_count=self.sampled_leaf_count,
            sampled_leaf_fraction=self.sampled_leaf_count/float(self.sample_leaf_count),
            sample_coverage_limited=self.sampled_leaf_count < self.sample_leaf_count,
            sample_row_storage_bytes=self.sample_values.nbytes, sample_row_storage_limit_bytes=SAMPLE_BYTES,
            operator_error_limit=OPERATOR_ERROR_LIMIT,
            error_semantics='measured on exactly evaluated sample rows; not a deterministic bound')

    def _index(self):
        """Block rows grouped by cluster level: ranges of one level are disjoint."""
        self.groups = {}
        for group in (self.near, self.far, self.dense_far):
            for row in group:
                self.groups.setdefault((int(self.tree.level[row.row]), row.kind), []).append(row)
        clusters = {}
        for (level, _), rows in self.groups.items():
            for row in rows:
                clusters.setdefault(level, {}).setdefault(row.start, []).append(row)
        self.group_index = {}
        self._reserve(16*(sum(len(rows) for rows in self.groups.values())
                          + sum(len(rows) for rows in clusters.values())))
        for key, rows in self.groups.items():
            rows.sort(key=lambda r: r.start)
            self.group_index[key] = (np.asarray([r.start for r in rows]), np.asarray([r.stop for r in rows]), rows)
        self.levels = []
        for level in sorted(clusters):
            starts = np.asarray(sorted(clusters[level]))
            members = [sorted(clusters[level][a], key=lambda r: r.kind) for a in starts]
            stops = np.asarray([rows[0].stop for rows in members])
            self.levels.append((starts, stops, members))
        # Establish this inside _index, before any product uses the indexes.
        self._product_layout = self._product_signature()

    def _passes(self, function):
        """``function(row)`` for every block row: groups in a fixed order, rows of one group on threads."""
        with self.product_scope():
            for key in sorted(self.groups):
                self._map(function, self.groups[key])

    def _absolute(self, row_scale=None, dimensionless=False, include_dimensionless=False):
        """Row sums/maxima and column sums/maxima of |H| (optionally row-scaled), one pass.

        With include_dimensionless, append the dimensionless row and column
        sums from the same reconstructed values, after the ordinary reductions.
        Column partial sums are kept per fixed chunk of block rows and added
        in chunk order, so the result does not depend on the thread count.
        """
        n = self.n
        rows_sum, rows_max = np.zeros(n), np.zeros(n)
        chunks = {}
        def visit(row):
            a, b = row.start, row.stop
            width = max(1, (4*1024**2)//max(1, 16*(b - a)))
            local_sum, local_max = np.zeros(b - a), np.zeros(b - a)
            col_sum, col_max = np.zeros(len(row.columns)), np.zeros(len(row.columns))
            scaled_sum = np.zeros(b - a) if include_dimensionless else None
            scaled_columns = np.zeros(len(row.columns)) if include_dimensionless else None
            scale = None if row_scale is None else row_scale[a:b, None]
            # Load a spooled partner row once per pass, even if several
            # reconstruction chunks use its factors. In-memory slices are views.
            u = row.u[:]
            v = None if row.v is None else row.v[:]
            for c0 in range(0, len(row.columns), width):
                cols = slice(c0, c0 + width)
                value = abs(u[:, cols] if v is None else u @ v[:, cols])
                if scale is not None:
                    value /= scale
                if dimensionless:
                    value *= self.compression_rows[a:b, None]
                    value *= self.compression_columns[None, row.columns[c0:c0+width]]
                local_sum += value.sum(axis=1); np.maximum(local_max, value.max(axis=1), out=local_max)
                col_sum[c0:c0+width] = value.sum(axis=0); col_max[c0:c0+width] = value.max(axis=0)
                if include_dimensionless:
                    if not dimensionless:
                        value *= self.compression_rows[a:b, None]
                        value *= self.compression_columns[None, row.columns[c0:c0+width]]
                    scaled_sum += value.sum(axis=1)
                    scaled_columns[c0:c0+width] = value.sum(axis=0)
            chunks[(row.kind, row.row)] = (row, local_sum, local_max, col_sum, col_max,
                                            scaled_sum, scaled_columns)
        self._passes(visit)
        cols_sum, cols_max = np.zeros(n), np.zeros(n)
        scaled_rows = np.zeros(n) if include_dimensionless else None
        scaled_cols = np.zeros(n) if include_dimensionless else None
        for key in sorted(chunks):
            row, local_sum, local_max, col_sum, col_max, scaled_sum, scaled_columns = chunks.pop(key)
            rows_sum[row.start:row.stop] += local_sum
            np.maximum(rows_max[row.start:row.stop], local_max, out=rows_max[row.start:row.stop])
            np.add.at(cols_sum, row.columns, col_sum)
            np.maximum.at(cols_max, row.columns, col_max)
            if include_dimensionless:
                scaled_rows[row.start:row.stop] += scaled_sum
                np.add.at(scaled_cols, row.columns, scaled_columns)
        result = (rows_sum, rows_max, cols_sum, cols_max)
        return result + (scaled_rows, scaled_cols) if include_dimensionless else result

    @timed_stage('hmatrix_norms')
    def _norms(self):
        uniform = (np.all(self.compression_rows == self.compression_rows[0])
                   and np.all(self.compression_columns == self.compression_columns[0]))
        norms = self._absolute(include_dimensionless=not uniform)
        rows_sum, rows_max, cols_sum, _ = norms[:4]
        # Original (unpermuted) numbering, as the tile operator exposes it.
        self.row_norm = np.empty(self.n); self.row_norm[self.order] = rows_sum + self.near_tail
        self.row_max = np.empty(self.n); self.row_max[self.order] = rows_max
        self.column_norm = np.empty(self.n); self.column_norm[self.order] = cols_sum
        # Compression error is measured on sample rows, not bounded per row:
        # the residual gate of hmatrix_factor uses the exact sample rows.
        self.row_error = np.zeros(self.n); self.row_error[self.order] = self.near_tail
        self.column_error = np.zeros(self.n)
        if uniform:
            scale = self.compression_rows[0]*self.compression_columns[0]
            self.dimensionless_norms = (float(rows_sum.max()*scale), float(cols_sum.max()*scale))
        else:
            scaled_rows, scaled_columns = norms[4:]
            self.dimensionless_norms = (float(scaled_rows.max()), float(scaled_columns.max()))

    @timed_stage('hmatrix_validation')
    def _validate(self):
        columns = np.arange(self.n)
        difference = np.empty(len(self.sample_rows))
        scaled_difference = np.empty(len(self.sample_rows))
        step = max(1, VALIDATION_CHUNK_BYTES // max(1, 16*self.n))
        for start in range(0, len(self.sample_rows), step):
            self.checkpoint()
            stop = start + step
            approximate = self._get_positions(self.sample_rows[start:stop], columns)
            error = abs(self.sample_values[start:stop] - approximate)
            difference[start:stop] = np.sum(error, axis=1)
            error *= self.compression_columns[None, :]
            scaled_difference[start:stop] = (error.sum(axis=1)
                + self.sample_tail[start:stop]*self.compression_columns.max())*self.compression_rows[self.sample_rows[start:stop]]
            del approximate, error
        norm = max(float(self.row_norm.max()), float(self.sample_norm.max()))
        self.operator_norm = norm
        self.sampled_row_errors = (difference + self.sample_tail)/norm
        # Diagnostic only. Quiet rows can be inaccurate relative to their own
        # scale while the physical and dimensionless normwise gates both pass.
        self.relative_row_errors = (difference + self.sample_tail)/np.maximum(self.sample_norm, 1e-300)
        self.sampled_row_error = float(self.sampled_row_errors.max())
        self.scaled_sampled_row_error = float(scaled_difference.max()/self.compression_norm)
        if not np.isfinite(self.scaled_sampled_row_error) or self.scaled_sampled_row_error > OPERATOR_ERROR_LIMIT:
            raise HMatrixRejected('Dimensionless sampled hierarchical operator error exceeds the release limit.')
        if not np.isfinite(self.sampled_row_error) or self.sampled_row_error > OPERATOR_ERROR_LIMIT:
            raise HMatrixRejected('Sampled hierarchical operator row error {:.3g} exceeds {:.3g}.'.format(
                self.sampled_row_error, OPERATOR_ERROR_LIMIT))

    # ---- interface ----------------------------------------------------------
    def __len__(self):
        return self.n

    def __matmul__(self, value):
        return self.matmul(value)

    @property
    def nbytes(self):
        return self.bytes

    def load(self):
        if getattr(self,'_cold',False):
            from .sharing import restore
            restore(self)

    def close(self):
        pass

    _owns_product = True

    def matmul(self, b, trans=0):
        if trans not in (0, 1, 2):
            raise ValueError('Invalid transpose mode')
        b = np.asarray(b); vector = b.ndim == 1
        if vector:
            b = b[:, None]
        if b.ndim != 2 or b.shape[0] != self.n or not b.shape[1] or not np.all(np.isfinite(b)):
            raise ValueError('Invalid operator RHS.')
        if trans == 0 and b.dtype == np.complex128 and b.flags.c_contiguous:
            # Each worker already gathers columns. Compose the two index
            # arrays instead of materializing a full permuted input batch.
            out = self._forward(b, self.order, scatter=True)
            return out[:, 0] if vector else out
        else:
            x = np.ascontiguousarray(b[self.order], dtype=complex)
            out = self.matmul_positions(x, trans)
            del x
        result = np.empty_like(out); result[self.order] = out
        return result[:, 0] if vector else result

    def _forward(self, x, order, scatter=False):
        out = np.zeros((self.n, x.shape[1]), complex)
        def visit(row):
            columns = row.columns if order is None else order[row.columns]
            gathered = x[columns]
            value = row.u @ gathered if row.v is None else row.u @ (row.v @ gathered)
            section = slice(row.start, row.stop)
            out[order[section] if scatter else section] += value
        self._passes(visit)
        return out

    def matmul_positions(self, x, trans=0):
        """Product in the permuted numbering; deterministic for any thread count."""
        if trans == 0:
            return self._forward(x, None)
        out = np.zeros((self.n, x.shape[1]), complex)
        def product(a, rhs):
            return a.T @ rhs if trans == 1 else adjoint_product(a, rhs)
        from ghost_backend.compressed.operator import _thread_budget
        workers = min(8, _thread_budget())
        batch_bytes = max(1, ADJOINT_BATCH_BYTES // workers)
        rows = sorted(self.near + self.far + self.dense_far, key=lambda row: (row.kind, row.row))
        chunks, chunk, size = [], [], 0
        for row in rows:
            required = 16*len(row.columns)*x.shape[1]
            if chunk and size + required > batch_bytes:
                chunks.append(chunk)
                chunk, size = [], 0
            chunk.append(row)
            size += required
        if chunk:
            chunks.append(chunk)
        def visit(batch):
            values = []
            for row in batch:
                self.checkpoint()
                y = x[row.start:row.stop]
                values.append(product(row.u, y) if row.v is None else product(row.v, product(row.u, y)))
            return values
        # Batches keep BLAS jobs coarse enough to amortize dispatch. At most
        # one batch per worker is retained, reduced in the original order.
        with self.product_scope():
            for start in range(0, len(chunks), workers):
                wave = chunks[start:start + workers]
                results = self._map(visit, wave)
                for batch, values in zip(wave, results):
                    for row, value in zip(batch, values):
                        for (a, b), offset in zip(row.ranges, row.offsets):
                            out[a:b] += value[offset:offset + b - a]
                del results, values, value
        return out

    def _blocks(self, positions):
        """Block rows meeting sorted permuted row ``positions``: (row, local rows, selected)."""
        for starts, stops, members in self.levels:
            index = np.searchsorted(stops, positions, side='right')
            inside = index < len(starts)
            inside[inside] &= starts[index[inside]] <= positions[inside]
            for k in np.unique(index[inside]):
                i, j = np.searchsorted(positions, (starts[k], stops[k]))
                for row in members[k]:
                    yield row, positions[i:j] - row.start, np.arange(i, j)

    def _get_positions(self, rows, cols):
        rows, cols = np.asarray(rows, np.int64), np.asarray(cols, np.int64)
        row_order, col_order = np.argsort(rows, kind='stable'), np.argsort(cols, kind='stable')
        sorted_rows, sorted_cols = rows[row_order], cols[col_order]
        result = np.zeros((len(rows), len(cols)), complex)
        for row, local_rows, selected_rows in self._blocks(sorted_rows):
            local_cols, selected_cols = row.local_columns(sorted_cols)
            if local_cols is None:
                continue
            result[np.ix_(row_order[selected_rows], col_order[selected_cols])] += row.values(local_rows, local_cols)
        return result

    def get(self, rows, cols):
        from ghost_backend.twod.assembly.compact import CompactOperator
        rows, cols = CompactOperator._ids(rows, self.n), CompactOperator._ids(cols, self.n)
        return self._get(rows, cols)

    def _get(self, rows, cols, row_plan=None, col_plan=None):
        if len(rows)*len(cols)*16 > DENSE_QUERY_BYTES:
            raise MemoryError('Coefficient query exceeds the 16 MiB workspace limit.')
        self.entries += len(rows)*len(cols); self.calls += 1
        self.max_entries = max(self.max_entries, len(rows)*len(cols))
        return self._get_positions(self.position[np.asarray(rows, np.int64)], self.position[np.asarray(cols, np.int64)])

    def plan(self, ids):
        return None

    def block_matmul(self, rows, cols, x, row_plan=None, col_plan=None, trans=0):
        """``A[rows, cols] @ x`` (or its transpose/adjoint) from retained factors."""
        if trans not in (0, 1, 2):
            raise ValueError('Invalid transpose mode')
        rows, cols = self.position[np.asarray(rows, np.int64)], self.position[np.asarray(cols, np.int64)]
        row_order, col_order = np.argsort(rows, kind='stable'), np.argsort(cols, kind='stable')
        sorted_rows, sorted_cols = rows[row_order], cols[col_order]
        x = np.asarray(x)
        def product(a, rhs):
            return a.T @ rhs if trans == 1 else adjoint_product(a, rhs)
        if trans == 0:
            result = np.zeros((len(rows), x.shape[1]), complex)
        else:
            result = np.zeros((len(cols), x.shape[1]), complex)
        for row, local_rows, selected_rows in self._blocks(sorted_rows):
            local_cols, selected_cols = row.local_columns(sorted_cols)
            if local_cols is None:
                continue
            u = row.u[local_rows]
            if trans == 0:
                rhs = x[col_order[selected_cols]]
                result[row_order[selected_rows]] += u[:, local_cols] @ rhs if row.v is None else u @ (row.v[:, local_cols] @ rhs)
            else:
                rhs = x[row_order[selected_rows]]
                result[col_order[selected_cols]] += (product(u[:, local_cols], rhs) if row.v is None
                                                     else product(row.v[:, local_cols], product(u, rhs)))
        return result

    def _within(self, r0, r1, c0, c1):
        """Block rows inside permuted rows [r0, r1), with their partner pieces inside [c0, c1).

        Hierarchical inverse blocks are unions of clusters, so every block
        row and partner range is either inside such a block or disjoint.
        """
        selected = {}
        for key in sorted(self.groups):
            starts, stops, rows = self.group_index[key]
            first, last = np.searchsorted(starts, r0), np.searchsorted(stops, r1, side='right')
            for row in rows[first:last]:
                pieces = [(int(offset), a - c0, b - c0) for (a, b), offset in zip(row.ranges, row.offsets)
                          if a >= c0 and b <= c1]
                if pieces:
                    selected.setdefault(key, []).append((row, pieces))
        return selected

    def range_workspace_bytes(self, r0, r1, c0, c1, width, adjoint=False, *, selected=None):
        """Bound output and per-level product temporaries, without coefficient copies."""
        if selected is None:
            selected = self._within(r0, r1, c0, c1)
        peak = 0
        for items in selected.values():
            # Price all tasks in a level, including results waiting for reduction.
            elements = 0
            for row, pieces in items:
                height = row.stop-row.start
                rank = row.u.shape[1] if row.v is not None else 0
                span = sum(b-a for _, a, b in pieces)
                elements += (4*span+3*height+3*rank) if adjoint else (4*height+3*rank)
            peak = max(peak, elements)
        return 16*int(width)*(peak+(c1-c0 if adjoint else r1-r0))

    def range_matmul(self, r0, r1, c0, c1, x, adjoint=False, *, selected=None):
        """``H[r0:r1, c0:c1] @ x`` (or its adjoint applied to ``x``) in permuted numbering."""
        if selected is None:
            selected = self._within(r0, r1, c0, c1)
        if not adjoint:
            out = np.zeros((r1 - r0, x.shape[1]), complex)
            def visit(item):
                row, pieces = item
                source = row.u if row.v is None else row.v
                # Every piece product owns its result. Accumulate into the
                # first one, keeping the existing source order.
                value = None
                for o, a, b in pieces:
                    product = source[:, o:o + b - a] @ x[a:b]
                    if value is None:
                        value = product
                    else:
                        value += product
                    del product
                if row.v is not None:
                    value = row.u @ value
                out[row.start - r0:row.stop - r0] += value
            for key in sorted(selected):
                self._map(visit, selected[key])
            return out
        out = np.zeros((c1 - c0, x.shape[1]), complex)
        def visit(item):
            row, pieces = item
            y = x[row.start - r0:row.stop - r0].conj()
            source = row.u
            if row.v is not None:
                y = row.u.T @ y
                source = row.v
            return [(a, b, (source[:, o:o + b - a].T @ y).conj()) for o, a, b in pieces]
        for key in sorted(selected):
            for parts in self._map(visit, selected[key]):
                for a, b, value in parts:
                    out[a:b] += value
        return out

    @contextmanager
    def product_scope(self):
        """Reuse one thread team for nested products; always join on exit."""
        from ghost_backend.compressed.operator import _thread_budget
        workers = min(8, _thread_budget())
        previous = _PRODUCT_EXECUTOR.get()
        if previous is not None and previous.operator is self and previous.workers <= workers:
            yield previous
            return
        owner = _ProductExecutor(self, workers)
        from contextlib import ExitStack
        from ghost_backend.execution.options import single_thread_blas
        with ExitStack() as scope:
            if workers > 1:
                scope.enter_context(single_thread_blas())
            scope.enter_context(_PRODUCT_EXECUTOR.override(owner))
            try:
                yield owner
            finally:
                owner.close()

    def _map(self, function, items):
        """Ordered results of ``function`` over items with disjoint outputs, on threads when large."""
        from ghost_backend.compressed.operator import _thread_budget
        workers = min(8, _thread_budget(), len(items))
        self.checkpoint()
        if workers < 2:
            result = []
            for item in items:
                self.checkpoint()
                result.append(function(item))
            return result
        with self.product_scope() as executor:
            return executor.map(function, items)

    def equilibrate(self):
        if self._sheet_scaling is not None:
            return self._sheet_scaling
        row = np.where(self.row_max > 0, self.row_max, 1.)
        _, _, sums, column = self._absolute(row[self.order])
        scale = np.empty(self.n); scale[self.order] = column
        total = np.empty(self.n); total[self.order] = sums
        scale = np.where(scale > 0, scale, 1.)
        result = row, scale, float(np.max(total/scale))
        if getattr(self, '_protect_rows', False) or getattr(self.oracle, 'kind', None) == 'sheet_dielectric':
            self._sheet_scaling = result
        return result

    def rebuild(self, tolerance):
        """Assemble again at another tolerance, in place (factors keep this object)."""
        self.verify_integrity('after assembly, before rebuild')
        from .sharing import before_rebuild
        before_rebuild(self)
        self.tolerance = float(tolerance)
        self.ledger.bytes -= self.bytes
        self.bytes = 0
        self.near = self.far = self.dense_far = self.sample_values = None
        # Each index also owns BlockRows. Drop them before allocating the
        # replacement, not at _index() after the new assembly is complete.
        self.groups = {}
        self.group_index = {}
        self.levels = []
        _assemble(self.oracle, [self])

    def balanced_scaling(self, row_scale, col_scale, starts):
        """``combined_regions.balanced_condition_scaling`` for this operator (one pass)."""
        from ghost_backend.twod.formulations.combined_regions import _balance
        starts = np.asarray(starts, int)
        labels = np.repeat(np.arange(len(starts)), np.diff(np.append(starts, self.n)))[self.order]
        inverse_rows = (1./np.asarray(row_scale, float))[self.order]
        parts = {}
        def visit(row):
            total = np.zeros((len(starts), len(row.columns)))
            weights = np.zeros((len(starts), row.stop - row.start))
            weights[labels[row.start:row.stop], np.arange(row.stop - row.start)] = inverse_rows[row.start:row.stop]
            width = max(1, (4*1024**2)//max(1, 16*(row.stop - row.start)))
            for c0 in range(0, len(row.columns), width):
                total[:, c0:c0 + width] = weights @ abs(row.values(None, slice(c0, c0 + width)))
            parts[(row.kind, row.row)] = (row, total)
        self._passes(visit)
        partial = np.zeros((len(starts), self.n))
        for key in sorted(parts):
            row, total = parts.pop(key)
            for (a, b), offset in zip(row.ranges, row.offsets):
                partial[:, a:b] += total[:, offset:offset + b - a]
        original = np.empty_like(partial); original[:, self.order] = partial
        return _balance(original/np.asarray(col_scale, float)[None, :], starts, row_scale, col_scale)

    @property
    def factor_class(self):
        from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
        return HMatrixFactor

    def sample_residual(self, x, b):
        """Exact-row residuals of the sample rows (original numbering of ``x``, ``b``)."""
        rows = self.order[self.sample_rows]
        return self.sample_values @ x[self.order] - b[rows], rows
