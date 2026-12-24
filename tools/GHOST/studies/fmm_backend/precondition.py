"""Preconditioners built from the FMM's own pieces, without new coefficients.

``LeafJacobi``   LU of each leaf's diagonal block.
``NearLU``       Sparse LU of the complete near field.
``HODLR``        A loose hierarchical inverse. Each off-diagonal block is sampled
                 by an FMM traversal restricted to the cluster pairs that cross
                 that split, so all blocks of a level share two traversals.
"""
import numpy as np
import scipy.linalg as la
from scipy import sparse
from scipy.sparse.linalg import splu

import native
from toeplitz import Row


class LU:
    """Pivoted LU whose solves only read the factor.

    LAPACK's getrs wrapper in SciPy shifts the pivot array in place during each
    call, so threads that share one factor through ``lu_solve`` corrupt memory.
    """
    def __init__(self, matrix, overwrite=False):
        lu, swaps = la.lu_factor(matrix, overwrite, check_finite=False)
        self.lu = np.asfortranarray(lu)
        self.permutation = np.arange(len(lu))
        for i, j in enumerate(swaps):
            self.permutation[[i, j]] = self.permutation[[j, i]]
        self.trsm, = la.get_blas_funcs(('trsm',), (self.lu,))
        self.nbytes = self.lu.nbytes+self.permutation.nbytes

    def solve(self, b):
        """Solve for row-major b (angles contiguous), without a transposed copy."""
        y = b[self.permutation].T
        y = self.trsm(1., self.lu, y, side=1, lower=1, trans_a=1, diag=1, overwrite_b=1)
        return self.trsm(1., self.lu, y, side=1, trans_a=1, overwrite_b=1).T

    def solve_transposed(self, b):
        y = self.trsm(1., self.lu, b.T, side=1)
        y = self.trsm(1., self.lu, y, side=1, lower=1, diag=1, overwrite_b=1).T
        result = np.empty_like(y)
        result[self.permutation] = y
        return result


class LeafJacobi:
    def __init__(self, fmm):
        self.fmm, self.blocks = fmm, []
        tree = fmm.tree
        for a, ranges, block in fmm.near:
            s, e = tree.start[a], tree.stop[a]
            offset = 0
            for lo, hi in ranges:
                if lo <= s and e <= hi:
                    self.blocks.append((s, e, LU(block[:, offset+s-lo:offset+e-lo])))
                offset += hi-lo
        self.bytes = sum(lu.nbytes for _, _, lu in self.blocks)

    def __call__(self, x):
        z = x[self.fmm.order]

        def leaf(t):
            s, e, factor = t
            z[s:e] = factor.solve(z[s:e])
        with self.fmm.pool.team():
            self.fmm.pool.run(leaf, self.blocks, [(e-s)**2 for s, e, _ in self.blocks])
        y = np.empty_like(z); y[self.fmm.order] = z
        return y


class NearLU:
    def __init__(self, fmm):
        self.fmm = fmm
        tree = fmm.tree
        rows, cols, values = [], [], []
        for a, ranges, block in fmm.near:
            r = np.arange(tree.start[a], tree.stop[a])
            c = np.concatenate([np.arange(s, e) for s, e in ranges])
            rows.append(np.repeat(r, len(c))); cols.append(np.tile(c, len(r))); values.append(block.ravel())
        matrix = sparse.csc_matrix((np.concatenate(values), (np.concatenate(rows), np.concatenate(cols))),
                                   shape=fmm.shape)
        self.lu = splu(matrix, permc_spec='COLAMD', options=dict(SymmetricMode=False))
        self.bytes = 20*(self.lu.L.nnz+self.lu.U.nnz)

    def __call__(self, x):
        y = np.empty_like(x)
        y[self.fmm.order] = self.lu.solve(x[self.fmm.order])
        return y


class CrossSampler:
    """Products with the off-diagonal blocks of every node at one tree level."""
    def __init__(self, fmm):
        self.fmm = fmm
        self.programs = {}
        tree = fmm.tree
        self.depth = int(tree.level.max())

        def split(a, b):
            """Level of the node whose two children separate clusters a and b (-1: same leaf)."""
            while a != b:
                if tree.level[a] >= tree.level[b]:
                    a = tree.parent[a]
                else:
                    b = tree.parent[b]
            return a
        self.far = [[] for _ in range(self.depth+1)]
        self.near = [[] for _ in range(self.depth+1)]
        for a, (o, r), columns, block, sources in fmm.m2l:
            groups, start = {}, 0
            for i, b in enumerate(sources):
                # Recover each source's slice from the concatenated translation.
                size = self._rank(fmm, columns, start)
                groups.setdefault(int(tree.level[split(a, b)]), []).append((start, start+size, i))
                start += size
            for level, spans in groups.items():
                pick = np.concatenate([np.arange(s, e) for s, e, _ in spans])
                whole = len(pick) == block.shape[1]
                part = block if whole else (Row([block.parts[i] for _, _, i in spans])
                                            if isinstance(block, Row) else block[:, pick])
                self.far[level].append(((o, r), columns if whole else columns[pick], part))
        leaves = {int(tree.start[k]): k for k in range(len(tree.start)) if tree.left[k] < 0}
        for a, ranges, block in fmm.near:
            column = 0
            for s, e in ranges:
                position = s
                while position < e:
                    b = leaves[position]; stop = int(tree.stop[b])
                    if b != a:
                        self.near[int(tree.level[split(a, b)])].append(
                            (int(tree.start[a]), int(tree.stop[a]), position, stop,
                             block[:, column:column+stop-position]))
                    column += stop-position; position = stop

    @staticmethod
    def _rank(fmm, columns, start):
        if not hasattr(fmm, '_source_sizes'):
            fmm._source_sizes = {t[1][0]: t[1][1] for t in fmm.up}
        return fmm._source_sizes[int(columns[start])]

    def product(self, level, x, adjoint=False, chunk=96):
        """Sum of the level's cross blocks times tree-ordered x (or their adjoint)."""
        with self.fmm.pool.team():
            if x.shape[1] <= chunk:
                return self._product(level, x, adjoint)
            y = np.empty((self.fmm.n, x.shape[1]), complex)
            for start in range(0, x.shape[1], chunk):
                y[:, start:start+chunk] = self._product(level, x[:, start:start+chunk], adjoint)
            return y

    def sample(self, level, columns, rng, chunk=96):
        """Random combinations of the level's blocks; the random input is not kept."""
        y = np.empty((self.fmm.n, columns), complex)
        for start in range(0, columns, chunk):
            shape = self.fmm.n, min(chunk, columns-start)
            y[:, start:start+chunk] = self.product(level, rng.standard_normal(shape)+1j*rng.standard_normal(shape))
        return y

    def _product(self, level, x, adjoint):
        if self.fmm.compiled:
            return native.level_product(self, level, x, adjoint)
        f = self.fmm
        m = x.shape[1]
        first, second = (f.sizes[1], f.sizes[0]) if not adjoint else (f.sizes[0], f.sizes[1])
        outgoing, incoming = np.zeros((first, m), complex), np.zeros((second, m), complex)
        y = np.zeros((f.n, m), complex)
        up, down = (f.up_levels, f.down_groups) if not adjoint else (f.down_levels, f.up_groups)
        # A cluster crossing a split at this level lies strictly below it.
        def rise(t):
            _, (o, r), (s, e, leaf), matrix, _ = t
            source = x[s:e] if leaf else outgoing[s:e]
            outgoing[o:o+r] = matrix.conj() @ source if adjoint else matrix @ source
        for tasks in reversed(up[level+1:]):
            f.pool.run(rise, tasks, [t[3].size for t in tasks])
        if not adjoint:
            def cross(t):
                (o, r), columns, block = t
                incoming[o:o+r] += block @ outgoing[columns]
            f.pool.run(cross, self.far[level], [t[2].size for t in self.far[level]])
            def close(t):
                a, b, s, e, block = t
                y[a:b] += block @ x[s:e]
        else:
            for (o, r), columns, block in self.far[level]:
                np.add.at(incoming, columns, block.conj().T @ outgoing[o:o+r]) if len(
                    np.unique(columns)) != len(columns) else incoming.__setitem__(
                        columns, incoming[columns]+block.conj().T @ outgoing[o:o+r])
            def close(t):
                a, b, s, e, block = t
                y[s:e] += block.conj().T @ x[a:b]
        for t in self.near[level]:
            close(t)
        def fall(t):
            _, (o, r), (s, e, leaf), matrix, _ = t
            value = matrix.conj().T @ incoming[o:o+r] if adjoint else matrix.T @ incoming[o:o+r]
            (y if leaf else incoming)[s:e] += value
        for groups in down[level+1:]:
            f.pool.run(lambda group: [fall(t) for t in group], groups,
                       [sum(t[3].size for t in g) for g in groups])
        return y


def _truncated_qr(y, tolerance):
    """(q, r, pivots) of y[:, pivots] = q r, cut at a relative pivot size.

    A tall block is first reduced by an ordinary blocked QR, so the slow
    pivoted factorization sees only a small square matrix.
    """
    first = None
    if y.shape[0] > 2*y.shape[1]:
        first, y = la.qr(y, mode='economic', check_finite=False)
    q, r, pivots = la.qr(y, mode='economic', pivoting=True, check_finite=False)
    size = abs(np.diag(r))
    rank = max(1, int(np.count_nonzero(size > tolerance*size[0])))
    q = q[:, :rank].copy() if first is None else first @ q[:, :rank]
    return q, r[:rank], pivots


class HODLR:
    """Loose approximate inverse; single or double precision."""
    def __init__(self, fmm, tolerance=1e-3, dtype=np.complex64, seed=0, maximum=2048):
        self.fmm, self.tolerance, self.dtype = fmm, tolerance, dtype
        tree = fmm.tree
        rng = np.random.default_rng(seed)
        sampler = CrossSampler(fmm)
        self.blocks = {}
        self.traversals, self.program = 0, None
        guess = 32
        for level in range(sampler.depth-1, -1, -1):
            nodes = [k for k in np.flatnonzero(tree.level == level) if tree.left[k] >= 0]
            if not nodes:
                continue
            pairs = [(int(tree.start[t]), int(tree.stop[t]), int(tree.start[s]), int(tree.stop[s]))
                     for k in nodes for t, s in ((tree.left[k], tree.right[k]), (tree.right[k], tree.left[k]))]
            y = sampler.sample(level, min(guess, maximum), rng)
            self.traversals += 1
            while True:
                width = y.shape[1]
                bases = fmm.pool.map(lambda p: _truncated_qr(y[p[0]:p[1]], .3*tolerance)[0], pairs)
                saturated = any(u.shape[1] > .85*width and width < min(p[1]-p[0], p[3]-p[2])
                                for u, p in zip(bases, pairs))
                if not saturated or width >= maximum:
                    break
                y = np.concatenate((y, sampler.sample(level, min(width//2+16, maximum-width), rng)), axis=1)
                self.traversals += 1
            del y
            guess = int(1.5*max(u.shape[1] for u in bases))+10
            probe = np.zeros((fmm.n, max(u.shape[1] for u in bases)), complex)
            for (a, b, c, d), u in zip(pairs, bases):
                probe[a:b, :u.shape[1]] = u
            image = sampler.product(level, probe, adjoint=True)
            self.traversals += 1
            del probe

            def compress(job):
                (a, b, c, d), u = job
                # u^H block = image^H: a pivoted QR of the image reveals the true rank.
                q, r, pivots = _truncated_qr(image[c:d, :u.shape[1]], .3*tolerance)
                back = np.empty((len(r), u.shape[1]), complex)
                back[:, pivots] = r
                return (u @ back.conj().T).astype(dtype), q.conj().T.astype(dtype)
            for (a, b, c, d), block in zip(pairs, fmm.pool.map(compress, list(zip(pairs, bases)))):
                self.blocks[a, c] = block
            del image, bases
        self._factor()

    def _factor(self):
        tree, fmm = self.fmm.tree, self.fmm
        self.steps = []

        def leaf(item):
            a, ranges, block = item
            s, e = int(tree.start[a]), int(tree.stop[a])
            offset = 0
            for lo, hi in ranges:
                if lo <= s and e <= hi:
                    return s, e, LU(block[:, offset+s-lo:offset+e-lo].astype(self.dtype))
                offset += hi-lo
        self.leaves = fmm.pool.map(leaf, fmm.near)
        parents = [k for k in range(len(tree.start)) if tree.left[k] >= 0]
        for level in sorted({int(tree.level[k]) for k in parents}, reverse=True):
            nodes = [k for k in parents if tree.level[k] == level]
            spans = [(int(tree.start[tree.left[k]]), int(tree.stop[tree.left[k]]),
                      int(tree.stop[tree.right[k]])) for k in nodes]
            pieces = [(self.blocks.pop((a, m)), self.blocks.pop((m, a))) for a, m, b in spans]
            # The left factors of one level occupy disjoint rows: one block solve
            # with everything below this level serves them all.
            width = max(max(p[0][0].shape[1], p[1][0].shape[1]) for p in pieces)
            z = np.zeros((fmm.n, width), self.dtype)
            for (a, m, b), ((ul, _), (ur, _)) in zip(spans, pieces):
                z[a:m, :ul.shape[1]], z[m:b, :ur.shape[1]] = ul, ur
            with fmm.pool.team():
                self._sweep(z)

            def build(job):
                (a, m, b), ((ul, vr), (ur, vl)) = job
                p, q = ul.shape[1], ur.shape[1]
                ul, ur = z[a:m, :p].copy(), z[m:b, :q].copy()
                core = np.eye(p+q, dtype=self.dtype)
                core[:p, p:] = vr @ ur
                core[p:, :p] = vl @ ul
                return a, m, b, ul, ur, vl, vr, LU(core)
            self.steps.append(fmm.pool.map(build, list(zip(spans, pieces))))
        self.bytes = sum(lu.nbytes for _, _, lu in self.leaves)+sum(
            sum(x.nbytes for x in t[3:7])+t[7].nbytes for step in self.steps for t in step)
        self.rank = max((max(t[3].shape[1], t[4].shape[1]) for step in self.steps for t in step), default=0)

    @staticmethod
    def _correct(t, x):
        a, m, b, ul, ur, vl, vr, core = t
        p = ul.shape[1]
        top, low = x[a:m], x[m:b]
        z = core.solve(np.concatenate((vr @ low, vl @ top)))
        top -= ul @ z[:p]
        low -= ur @ z[p:]

    def _sweep(self, z):
        """Apply the inverse built so far to tree-ordered z in place."""
        if self.fmm.compiled and self.dtype == np.complex128:
            if self.program is None or self.program[0] != len(self.steps):
                self.program = len(self.steps), *native.sweep_program(self.leaves, self.steps, self.fmm.pool.workers)
            _, program, height = self.program
            program.run(self.fmm.pool, [z, np.empty((height, z.shape[1]), complex)])
            return
        def leaf(t):
            s, e, factor = t
            z[s:e] = factor.solve(z[s:e])
        pool = self.fmm.pool
        pool.run(leaf, self.leaves, [(e-s)**2 for s, e, _ in self.leaves])
        for step in self.steps:
            pool.run(lambda t: self._correct(t, z), step, [t[3].size+t[4].size for t in step])

    def __call__(self, x):
        with self.fmm.pool.team():
            return self._apply(x)

    def _apply(self, x):
        fmm = self.fmm
        # Per-column scaling keeps single precision safe for any excitation.
        scale = np.maximum(np.max(abs(x), axis=0), 1e-300)
        z = (x[fmm.order]/scale).astype(self.dtype)

        self._sweep(z)
        y = np.empty(x.shape, complex)
        y[fmm.order] = z*scale
        return y

    def adjoint(self, x):
        """Conjugate-transposed inverse, for condition estimates."""
        order = self.fmm.order
        z = np.conj(x[order]).astype(self.dtype)
        for step in reversed(self.steps):
            for a, m, b, ul, ur, vl, vr, core in step:
                p = ul.shape[1]
                w = core.solve_transposed(np.concatenate((ul.T @ z[a:m], ur.T @ z[m:b])))
                z[m:b] -= vr.T @ w[:p]
                z[a:m] -= vl.T @ w[p:]
        for s, e, factor in self.leaves:
            z[s:e] = factor.solve_transposed(z[s:e])
        y = np.empty(x.shape, complex)
        y[order] = z.conj()
        return y
