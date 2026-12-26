"""A smaller hierarchical inverse for the compiled FMM.

It approximates the same inverse as ``precondition.HODLR`` with three changes:

* Each level is compressed and factored before the next one is sampled, reusing
  one array, because the build and not the finished inverse sets peak memory.
* The low-rank factors can be stored in single precision (``single``). The
  arithmetic, leaf factors and cores stay double.
* The top levels can be regenerated (``regenerated``). An off-diagonal level is
  close to C G^-1 R, with C and R some of its own columns and rows and G their
  crossing. The FMM applies C and R, so only a small core is stored:

      B^-1 = L^-1 - L^-1 C (G + R L^-1 C)^-1 R L^-1,

  where L is everything below that level. Each such level applies L^-1 twice.
"""
import numpy as np
import scipy.linalg as la

import native
from ghost_backend.execution.memory import release_free_heap
from precondition import CrossSampler, LU, _truncated_qr

CHUNK = 96


def _pieces(spans, width, workers):
    """(span index, start, stop): tall spans are cut so that every worker has one."""
    out = []
    for i, (a, b) in enumerate(spans):
        parts = max(1, min(-(-workers//len(spans)), (b-a)//(2*width)))
        out += [(i, a+(b-a)*k//parts, a+(b-a)*(k+1)//parts) for k in range(parts)]
    return out


def _orthogonalize(pool, y, spans, widths, tolerance):
    """Replace each y[span] by an orthonormal basis; returns (rank, back) with y = basis @ back."""
    pieces = _pieces(spans, max(widths), pool.workers)

    def reduce(piece):
        i, a, b = piece
        q, r = la.qr(y[a:b, :widths[i]], mode='economic', check_finite=False)
        y[a:b, :q.shape[1]] = q
        return q.shape[1], r
    reduced = pool.map(reduce, pieces)

    def truncate(i):
        mine = [r for p, (_, r) in zip(pieces, reduced) if p[0] == i]
        q, r, pivots = _truncated_qr(np.concatenate(mine), tolerance)
        back = np.empty((len(r), widths[i]), complex)
        back[:, pivots] = r
        return q, back
    truncated = pool.map(truncate, range(len(spans)))
    offsets, seen = [], {}
    for p, (height, _) in zip(pieces, reduced):
        offsets.append(seen.get(p[0], 0)); seen[p[0]] = offsets[-1]+height

    def finish(job):
        (i, a, b), (height, _), offset = job
        q = truncated[i][0]
        y[a:b, :q.shape[1]] = y[a:b, :height] @ q[offset:offset+height]
    pool.map(finish, zip(pieces, reduced, offsets))
    return [(q.shape[1], back) for q, back in truncated]


def _pivot_rows(pool, y, spans, widths, tolerance=0.):
    """Rows of each y[span] that span it, by LU with tournament pivoting."""
    pieces = _pieces(spans, max(widths), pool.workers)

    def select(rows, matrix, keep):
        lu, swaps = la.lu_factor(matrix, check_finite=False, overwrite_a=True) if matrix.shape[0] >= matrix.shape[1] \
            else la.lapack.zgetrf(matrix)[:2]
        order = np.arange(len(rows))
        for i, j in enumerate(swaps):
            order[[i, j]] = order[[j, i]]
        size = abs(np.diag(lu))
        rank = max(1, int(np.count_nonzero(size > tolerance*size[0])))
        return rows[order[:min(keep, rank)]]
    first = pool.map(lambda p: select(np.arange(p[1], p[2]), np.array(y[p[1]:p[2], :widths[p[0]]], order='F'),
                                      widths[p[0]]), pieces)

    def final(i):
        mine = [rows for p, rows in zip(pieces, first) if p[0] == i]
        if len(mine) == 1:
            return mine[0]
        rows = np.concatenate(mine)
        return select(rows, np.array(y[rows, :widths[i]], order='F'), widths[i])
    return pool.map(final, range(len(spans)))


class _Regenerated:
    """Selected rows and columns, and the core, of one level's blocks."""
    def __init__(self, inverse, level, spans, rows):
        f, product = inverse.fmm, inverse.sampler.product
        self.level, self.rows = level, rows
        width = max(map(len, rows))
        swapped = [spans[i ^ 1] for i in range(len(spans))]      # each block's columns lie in the other half
        crossing = product(level, self._units(f.n, rows, 0, width), adjoint=True)
        self.columns = _pivot_rows(f.pool, crossing, swapped, [len(r) for r in rows])
        del crossing
        if any(len(c) != len(r) for c, r in zip(self.columns, rows)):
            raise np.linalg.LinAlgError('A regenerated level has dependent rows.')
        cores = [np.zeros((len(rows[i])+len(rows[i+1]),)*2, complex) for i in range(0, len(rows), 2)]
        for start in range(0, width, CHUNK):
            stop = min(width, start+CHUNK)
            c = product(level, self._units(f.n, self.columns, start, stop))
            rlc = product(level, inverse.solve_ordered(c.copy()))
            for i, core in enumerate(cores):
                j1, j2 = rows[2*i], rows[2*i+1]
                p, one, two = len(j1), max(0, min(len(j1), stop)-start), max(0, min(len(j2), stop)-start)
                core[:p, start:start+one], core[p:, start:start+one] = c[j1, :one], rlc[j2, :one]
                core[p:, p+start:p+start+two], core[:p, p+start:p+start+two] = c[j2, :two], rlc[j1, :two]
        self.cores = f.pool.map(LU, cores)
        self.bytes = sum(c.nbytes for c in self.cores)

    @staticmethod
    def _units(n, ids, start, stop):
        e = np.zeros((n, stop-start), complex)
        for i in ids:
            i = i[start:stop]
            e[i, np.arange(len(i))] = 1
        return e

    def coefficients(self, y, adjoint=False):
        """The core solve between two products with this level."""
        source, target = (self.columns, self.rows) if adjoint else (self.rows, self.columns)
        e = np.zeros_like(y)
        for i, core in enumerate(self.cores):
            w = np.concatenate((y[source[2*i]], y[source[2*i+1]]))
            v = core.solve_transposed(w.conj()).conj() if adjoint else core.solve(w)
            e[target[2*i]], e[target[2*i+1]] = v[:len(target[2*i])], v[len(target[2*i]):]
        return e


class Compact:
    """Drop-in replacement for ``HODLR`` when the FMM is compiled."""
    def __init__(self, fmm, tolerance=1e-8, regenerated=0, single=False, seed=0, maximum=2048):
        if not fmm.compiled:
            raise ValueError('The compact inverse needs the compiled traversals.')
        self.fmm, self.sampler, self.traversals = fmm, CrossSampler(fmm), 0
        self.steps, self.tops, self.programs = [], [], {}
        tree, dtype, rng = fmm.tree, np.complex64 if single else complex, np.random.default_rng(seed)

        def leaf(item):
            a, ranges, block = item
            s, e, offset = int(tree.start[a]), int(tree.stop[a]), 0
            for lo, hi in ranges:
                if lo <= s and e <= hi:
                    return s, e, LU(block[:, offset+s-lo:offset+e-lo])
                offset += hi-lo
        self.leaves = fmm.pool.map(leaf, fmm.near)
        rank, growth, self.rank = 21, 1.5, 0
        for level in range(self.sampler.depth-1, -1, -1):
            nodes = [k for k in np.flatnonzero(tree.level == level) if tree.left[k] >= 0]
            if not nodes:
                continue
            spans = [(int(tree.start[c]), int(tree.stop[c])) for k in nodes for c in (tree.left[k], tree.right[k])]
            regenerate = level < regenerated
            release_free_heap()          # large freed arrays otherwise stay resident
            # Ranks grow by a similar factor from level to level.
            width = min(maximum, int(1.25*max(1.2, growth)*rank)+10)
            y = self.sampler.sample(level, width, rng)
            while True:
                self.traversals += 1
                widths = [y.shape[1]]*len(spans)
                if regenerate:
                    rows = _pivot_rows(fmm.pool, y, spans, widths, .3*tolerance)
                    found = [len(r) for r in rows]
                else:
                    z = y.copy()      # y may still need more columns
                    kept = _orthogonalize(fmm.pool, z, spans, widths, .3*tolerance)
                    found = [r for r, _ in kept]
                full = [r > .85*y.shape[1] and y.shape[1] < min(b-a, d-c) for r, (a, b), (c, d) in zip(
                    found, spans, [spans[i ^ 1] for i in range(len(spans))])]
                if not any(full) or y.shape[1] >= maximum:
                    break
                y = np.concatenate((y, self.sampler.sample(level, min(y.shape[1]//2+16, maximum-y.shape[1]), rng)), axis=1)
            growth, rank = max(found)/rank, max(found)
            self.rank = max(self.rank, rank)
            if regenerate:
                del y
                self.tops.append(_Regenerated(self, level, spans, rows))
            else:
                y = None
                self._store(level, spans, z[:, :rank], found, .3*tolerance, dtype)
                del z
        self.bytes = sum(lu.nbytes for _, _, lu in self.leaves)+sum(t.bytes for t in self.tops)+sum(
            sum(x.nbytes for x in t[3:7])+t[7].nbytes for step in self.steps for t in step)

    def _store(self, level, spans, u, ranks, tolerance, dtype):
        """Compress and factor one level; u holds an orthonormal basis of each block's range."""
        for (a, b), r in zip(spans, ranks):
            u[a:b, r:] = 0
        image = self.sampler.product(level, u, adjoint=True)      # u^H block = image^H
        swapped = [spans[i ^ 1] for i in range(len(spans))]
        kept = _orthogonalize(self.fmm.pool, image, swapped, ranks, tolerance)

        def rotate(job):
            (a, b), (c, d), r, (k, back) = job
            u[a:b, :k] = u[a:b, :r] @ back.conj().T
            u[a:b, k:] = 0
            return image[c:d, :k].conj().T.astype(dtype)
        v = self.fmm.pool.map(rotate, zip(spans, swapped, ranks, kept))
        del image
        u = np.ascontiguousarray(u[:, :max(k for k, _ in kept)])
        self.solve_ordered(u)

        def build(i):
            (a, m), (_, b), p, q = spans[i], spans[i+1], kept[i][0], kept[i+1][0]
            vr, vl = v[i], v[i+1]
            core = np.eye(p+q, dtype=complex)
            core[:p, p:], core[p:, :p] = vr @ u[m:b, :q], vl @ u[a:m, :p]
            return a, m, b, u[a:m, :p].astype(dtype), u[m:b, :q].astype(dtype), vl, vr, LU(core)
        self.steps.append(self.fmm.pool.map(build, range(0, len(spans), 2)))
        self.programs = {}

    # -- solves ----------------------------------------------------------------
    def _sweep(self, z, adjoint):
        if adjoint not in self.programs:
            self.programs[adjoint] = native.sweep_program(self.leaves, self.steps, self.fmm.pool.workers, adjoint)
        program, height = self.programs[adjoint]
        if adjoint:
            np.conj(z, out=z)
        program.run(self.fmm.pool, [z, np.empty((height, z.shape[1]), complex)])
        return np.conj(z, out=z) if adjoint else z

    def solve_ordered(self, z, adjoint=False, tops=None):
        """The inverse built so far (or its adjoint) times tree-ordered z, reusing z."""
        tops = len(self.tops) if tops is None else tops
        if not tops:
            return self._sweep(z, adjoint)
        top = self.tops[tops-1]
        y = self.solve_ordered(z, adjoint, tops-1)
        e = top.coefficients(self.sampler.product(top.level, y, adjoint), adjoint)
        y -= self.solve_ordered(self.sampler.product(top.level, e, adjoint), adjoint, tops-1)
        return y

    def _apply(self, x, adjoint):
        order = self.fmm.order
        y = np.empty(x.shape, complex)
        y[order] = self.solve_ordered(np.array(x[order], complex, order='C'), adjoint)
        return y

    def __call__(self, x):
        return self._apply(x, False)

    def adjoint(self, x):
        return self._apply(x, True)
