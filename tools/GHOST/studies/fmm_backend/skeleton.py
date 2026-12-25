"""A direct solver made from the FMM's own pieces: recursive skeletonization.

Seen from outside, a cluster of unknowns is nearly dependent. With index sets S and R,
A[:, R] = A[:, S] Tc and A[R, :] = Tr A[S, :] hold for every coefficient that leaves the
cluster. Subtracting Tr times the equations S from the equations R leaves R without any
coupling to the outside, so each cluster solves them alone and hands the remaining
equations to its parent (Martinsson and Rokhlin 2005; Ho and Greengard 2012). Storage
grows with the sum of squared ranks, without the long low-rank factors that a
hierarchical low-rank inverse keeps at every level.

Which unknowns those equations determine is chosen by pivoting, as in the ULV
factorization of Chandrasekaran, Gu and Pals (2006). Eliminating the unknowns R instead
is simpler but unstable: densities that hardly radiate also hardly act on their own
cluster. The price is that the remaining unknowns z radiate through a small matrix, and
the eliminated ones through a known term:   sources on S = v z + g.

No coefficient is computed anew. Blocks between nearby clusters come from the operator's
near field, blocks between separated ones from its translations, and everything outside a
cluster's neighbours acts through its expansions, which stand in for a proxy surface.
"""
import ctypes as ct
from contextlib import nullcontext
from functools import lru_cache
import threading
import weakref

import numpy as np
from scipy import fft
import scipy.linalg as la
from scipy.linalg import cython_lapack

import native
from farfield import hankel
from precondition import LU

# The random combinations read this table round and round, so its length is a prime. With 2^18, a neighbour of
# 1,536 equations got the same combinations again after 512, and the rank came out far too small.
RANDOM = 262139
OVERSAMPLING = 16           # random combinations beyond the expected rank


def _record(*names):
    return np.dtype([(n, 'i8') for n in names])


PART = _record('weight', 'a', 'rows', 'down', 'across')
CLUSTER = _record('equations', 'sources', 'row', 'source', 'unknown', 'part0', 'part1', 'parts0', 'parts1', 'a', 'stride',
                  'v', 'v_stride', 'kept', 'kept_sources', 'order0', 'order1', 'order2', 'lasting', 'passing')
LEVEL = np.dtype([(n, 'i8') for n in ('clusters', 'oversampling', 'random_size')]
                 + [('share', 'f8'), ('tolerance', 'f8'), ('cluster', 'i8'), ('random', 'i8')])
BLOCK = _record('target', 'stride', 'rows', 'cols', 'near', 'near_stride', 'row', 'col', 'first', 'last')
FACTOR = _record('left', 'left_stride', 'right', 'right_stride', 'rows', 'cols', 'g', 'l', 'r')


@lru_cache(None)
def _library():
    library = ct.CDLL(str(native.build(source='skeleton.c', entry='skeleton_eliminate')))
    p, i = ct.c_void_p, ct.c_int64
    library.skeleton_eliminate.argtypes = [p, p, p]
    library.skeleton_blocks.argtypes = [p, i, p, p, p]
    library.skeleton_free.argtypes, library.skeleton_free.restype = [p], None
    blas = np.array([native._address('zgemm'), native._address('ztrsm'), native._address('zgetrf', cython_lapack)], 'i8')
    return library, blas


def _owned(address, shapes):
    """Matrices one after another in memory that ``skeleton.c`` allocated; freed with the last of them."""
    total = sum(r*c for r, c in shapes)
    memory = (ct.c_double*max(2, 2*total)).from_address(int(address))
    weakref.finalize(memory, _library()[0].skeleton_free, int(address))
    data, result, at = np.frombuffer(memory, complex), [], 0
    for r, c in shapes:
        result.append(data[at:at+r*c].reshape(r, c)); at += r*c
    return result


class _Triangles:
    """Solves with (L U)^T, both factors in one array by columns; the interface of ``precondition.LU``."""
    def __init__(self, lu):
        self.lu, self.permutation, self.nbytes = lu.T, np.arange(len(lu)), lu.nbytes


class _Step:
    """One cluster's elimination: every matrix its part of a solve needs."""
    __slots__ = ('rows', 'kept_rows', 'solved', 'kept', 'sources', 'kept_sources',
                 'tr', 'tc', 'lu', 'below', 'back', 'emit', 'coupling', 'partner')

    @property
    def nbytes(self):
        return sum(getattr(self, name).nbytes for name in self.__slots__[:-1] if getattr(self, name) is not None)


class Skeleton:
    """Approximate inverse of a compiled FMM operator on an even tree (see ``fmm.Tree``)."""
    def __init__(self, fmm, tolerance=1e-10, allowance=None):
        """``allowance(kept, coming)`` may stop the build: see ``limits.Allowance``."""
        self.fmm, self.tolerance, self.allowance = fmm, tolerance, allowance or (lambda kept, coming: None)
        tree = fmm.tree
        if tree.adjacent is None:
            raise ValueError('Skeletonization needs an even tree.')
        scales = fmm.scales()
        self.row, self.column = scales.row[fmm.order], scales.column[fmm.order]
        self.levels, self.programs, self.share, self.height = [], {}, .5, 0
        self.random = np.random.default_rng(1).standard_normal((RANDOM, 2)).view(complex)[:, 0]
        self._read()
        for level in range(len(fmm.levels)-1, 0, -1):
            clusters = [int(k) for k in fmm.levels[level]]
            steps = dict(zip(clusters, self._eliminate(clusters)))
            native.trim()
            self.levels.append([steps[k] for k in clusters])
            parents = [int(k) for k in fmm.levels[level-1]]
            self.allowance(sum(s.nbytes for level in self.levels for s in level), self._next(parents, steps))
            with self.fmm.pool.team() if len(parents) >= self.fmm.pool.workers else nullcontext():
                self._merge(parents, steps)
            native.trim()       # each level's matrices differ in size, so the allocator reuses little
        root = int(fmm.levels[0][0])
        self.root = self.rows[root], self.unknowns[root], LU(self.diagonal[root], True)
        self.rank = max((max(len(s.kept_rows), len(s.kept_sources)) for level in self.levels for s in level), default=0)
        self.bytes = sum(s.nbytes for level in self.levels for s in level)+sum(x.nbytes for x in self.root)
        # Only the solve's own data outlives the build.
        for name in ('blocks', 'diagonal', 'rows', 'columns', 'unknowns', 'radiation', 'expansions', 'far', 'transfers',
                     'position', 'random', 'allowance'):
            delattr(self, name)
        native.trim()

    def _run(self, count, entry, *arguments):
        """Many small tasks share the threads. A few large ones leave them to LAPACK."""
        pool, counter = self.fmm.pool, np.zeros(1, 'i8')
        call = lambda _=0: entry(*arguments, counter.ctypes.data)
        if pool.executor and count >= pool.workers:
            with pool.team():
                failed = list(pool.executor.map(call, range(pool.workers)))
        else:
            failed = [call()]
        if any(failed):
            raise MemoryError('The skeleton inverse could not allocate its workspace.')

    # -- the operator's pieces ---------------------------------------------------
    def _read(self):
        f, tree = self.fmm, self.fmm.tree
        # Of each cluster: its equations, unknowns and source points (tree positions), its own block,
        # and the matrix from unknowns to sources (None: they are the same).
        self.rows, self.columns, self.unknowns, self.diagonal, self.radiation = {}, {}, {}, {}, {}
        self.blocks, self.position = {}, {}        # (a, b) -> A[rows of a, columns of b] of neighbours
        starts = {int(tree.start[k]): int(k) for k in f.levels[-1]}
        for a, ranges, block in f.near:
            a = int(a)
            self.rows[a] = self.columns[a] = self.unknowns[a] = np.arange(tree.start[a], tree.stop[a])
            self.radiation[a], at = None, 0
            for s, e in ranges:
                while s < e:
                    b = starts[s]; size = int(tree.stop[b])-s
                    part = block[:, at:at+size]
                    if a == b:
                        self.diagonal[a] = part
                    else:
                        self.blocks[a, b] = part
                    at += size; s += size
        # (medium, side): cluster -> modes x active rows or columns; side 0 tests, side 1 radiates
        self.expansions, self.transfers, self.far, self.weights = {}, {}, {}, {}
        for i, (up, down, cross) in enumerate(f.media_slices):
            for side, table in enumerate((f.down[down], f.up[up])):
                self.expansions[i, side] = {int(k): m for _, _, (_, _, leaf), m, k in table if leaf}
                self.transfers[i, side] = {int(k): m for _, _, (_, _, leaf), m, k in table if not leaf}
            for a, _, _, block, sources in f.m2l[cross]:
                self.far.setdefault(i, {}).update({(int(a), int(b)): part for b, part in zip(sources, block.parts)})
        # How strongly the other side's scaled functionals act on this side's modes.
        for i, side in self.expansions:
            scale = (self.column, self.row)[side]
            self.weights[i, side] = max((float((abs(m).max(0)/scale[self.rows[k]]).max())
                                         for k, m in self.expansions[i, 1-side].items()), default=0.)

    def _outside(self, k, side):
        """[(row weights, matrix)]: what couples cluster k to the outside, equations (side 0) or sources (1) as columns."""
        parts = []
        for l in self.fmm.tree.adjacent[k]:
            if l != k and (l, k) in self.blocks:
                parts.append((1/self.row[self.rows[l]], self.blocks[l, k]) if side else
                             (1/self.column[self.columns[l]], self.blocks[k, l].T))
        for i, medium in enumerate(self.fmm.system.media):
            modes = self.expansions[i, side].get(k)
            if modes is not None:
                parts.append((self._proxy(medium.k, side, k, len(modes)//2)*self.weights[i, side], modes))
        return parts

    def _proxy(self, k, side, cluster, p):
        """Size of each scaled mode's field at the nearest separated cluster."""
        tree = self.fmm.tree
        h = abs(hankel(complex(k), [tree.reach[side, cluster]], max(p, 1))[:p+1, 0])/4
        return h[abs(np.arange(-p, p+1))]*self.fmm.expansion_scale(k, p, tree.disc[cluster])

    # -- elimination -------------------------------------------------------------
    def _eliminate(self, clusters):
        """One _Step per cluster of a level; updates the own blocks, radiation and positions."""
        table, parts, keep = np.zeros(len(clusters), CLUSTER), [], []
        spans = []
        for k in clusters:
            for side in (0, 1):
                found = self._outside(k, side)
                spans.append((len(parts), len(found)))
                for weight, matrix in found:
                    down, across = (s//16 for s in matrix.strides)
                    if matrix.shape[1] == 1:            # NumPy leaves the step of a lone column undefined
                        down, across = (down, 1) if down >= 1 else (1, 1)
                    keep.append((weight, matrix))
                    parts.append((weight.ctypes.data, matrix.ctypes.data, len(weight), down, across))
        parts = np.array(parts, PART)
        orders = []
        for i, (k, c) in enumerate(zip(clusters, table)):
            rows, columns, unknowns = self.rows[k], self.columns[k], self.unknowns[k]
            a, v = self.diagonal[k], self.radiation[k]
            scales = self.row[rows], self.column[columns], self.column[unknowns]
            order = [np.empty(len(ids), 'i8') for ids in (rows, columns, unknowns)]
            keep.append(scales); orders.append(order)
            c['equations'], c['sources'] = len(rows), len(columns)
            c['row'], c['source'], c['unknown'] = (s.ctypes.data for s in scales)
            for side in (0, 1):
                first, count = spans[2*i+side]
                c['part%d' % side], c['parts%d' % side] = parts.ctypes.data+first*PART.itemsize, count
            c['a'], c['stride'] = a.ctypes.data, a.strides[0]//16
            if v is not None:
                c['v'], c['v_stride'] = v.ctypes.data, v.strides[0]//16
            for j in range(3):
                c['order%d' % j] = order[j].ctypes.data
        level = np.zeros((), LEVEL)
        level['clusters'], level['oversampling'], level['tolerance'] = len(clusters), OVERSAMPLING, self.tolerance
        level['share'], level['cluster'] = self.share, table.ctypes.data
        level['random'], level['random_size'] = self.random.ctypes.data, len(self.random)
        library, blas = _library()
        self._run(len(clusters), library.skeleton_eliminate, level.ctypes.data, blas.ctypes.data)

        self.share = max(float((table[kept]/np.maximum(table[size], 1)).max()) for kept, size in (
            ('kept', 'equations'), ('kept_sources', 'sources')))
        steps = []
        for k, c, order in zip(clusters, table, orders):
            s, n, m, q, w = _Step(), *(int(c[x]) for x in ('equations', 'sources', 'kept', 'kept_sources'))
            rows, columns, unknowns = self.rows[k], self.columns[k], self.unknowns[k]
            sr, sc = order[0][:q], order[1][:w]
            s.rows, s.kept_rows = rows[order[0][q:]], rows[sr]
            s.sources, s.kept_sources = columns[order[1][w:]], columns[sc]
            s.solved, s.kept = unknowns[order[2][:n-q]], unknowns[order[2][n-q:]]
            s.tr, s.tc, lu, s.below, s.back, s.emit = _owned(
                c['lasting'], [(n-q, q), (w, m-w), (n-q, n-q), (q, n-q), (n-q, q), (w, n-q)])
            s.lu, s.partner, s.coupling = _Triangles(lu), None, None
            self.diagonal[k], self.radiation[k] = _owned(c['passing'], [(q, q), (w, q)])
            self.position[k] = sr, sc
            steps.append(s)
        return steps

    def _next(self, parents, steps):
        """Bytes of the coefficients between neighbours that ``_merge`` allocates."""
        tree = self.fmm.tree
        rows, columns = ({k: sum(len(getattr(steps[c], name)) for c in (int(tree.left[k]), int(tree.right[k]))) for k in parents}
                         for name in ('kept_rows', 'kept_sources'))
        return 16*sum(rows[a]*columns[b] for a in parents for b in tree.adjacent[a])

    def _merge(self, parents, steps):
        """Active sets, blocks and expansions of the next level."""
        f, tree = self.fmm, self.fmm.tree
        children = {k: (int(tree.left[k]), int(tree.right[k])) for k in parents}
        # take() keeps the rows contiguous, which indexing does not promise.
        reduced = {key: {k: e.take(self.position[k][key[1]], 1) for k, e in table.items()} for key, table in self.expansions.items()}
        self.expansions = {}        # only the kept columns are needed from here on
        tasks, factors, keep, transforms, lock = [], [], [], {}, threading.Lock()

        def factor(left, part, right):
            g = np.ascontiguousarray(part.g)
            keep.append(g)
            return (*((0, 0) if left is None else (left.ctypes.data, left.shape[1])), right.ctypes.data, right.shape[1],
                    *part.shape, g.ctypes.data, part.left.ctypes.data, part.right.ctypes.data)

        def large(target, left, part, right):
            """target += left.T @ part @ right by FFT, later and together with the other products of ``right``."""
            transforms.setdefault((id(right), id(part.right)), (right, []))[1].append((target, left, part))

        def transform(item):
            """Only one spectrum and one product per thread are in memory."""
            right, products = item
            n = fft.next_fast_len(max(sum(part.shape) for _, _, part in products)-1)
            spectrum = products[0][2].radiated(right, n)
            for target, left, part in products:
                moved = part.received(spectrum, n)
                moved = moved if left is None else left.T @ moved
                with lock:              # another medium may add to the same block
                    target += moved

        def coupling(target, a, b):
            """target = A[kept equations of a, kept sources of b]"""
            (ra, _), (_, cb), near, first = self.position[a], self.position[b], self.blocks.get((a, b)), len(factors)
            if near is None:
                target = target[:len(ra), :len(cb)]
                for i, table in self.far.items():
                    if (a, b) in table:
                        item = reduced[i, 0][a], table[a, b], reduced[i, 1][b]
                        if item[1].spectral and target.size:
                            large(target, *item)
                        else:
                            factors.append(factor(*item))
            source = (0, 0) if near is None else (near.ctypes.data, near.strides[0]//16)
            tasks.append((target.ctypes.data, target.strides[0]//16, len(ra), len(cb), *source, ra.ctypes.data, cb.ctypes.data,
                          first, len(factors)))
        blocks, expansions = {}, {}
        for a in parents:
            l, r = children[a]
            for i, j in ((l, r), (r, l)):
                steps[i].partner = steps[j]
                steps[i].coupling = np.zeros((len(steps[i].kept_rows), len(steps[j].kept_sources)), complex)
                coupling(steps[i].coupling, i, j)
            rows = [len(steps[c].kept_rows) for c in children[a]]
            for b in tree.adjacent[a]:
                if a != b:
                    columns = [len(steps[c].kept_sources) for c in children[b]]
                    blocks[a, b] = block = np.zeros((sum(rows), sum(columns)), complex)
                    for i, c in enumerate(children[a]):
                        for j, d in enumerate(children[b]):
                            coupling(block[i*rows[0]:, j*columns[0]:], c, d)
        for (i, side), transfers in self.transfers.items():
            below, table = reduced[i, side], expansions.setdefault((i, side), {})
            for k in parents:
                if k not in transfers:
                    continue
                parts, at = iter(transfers[k].parts), 0
                table[k] = e = np.zeros((transfers[k].shape[0], sum(len(self.position[c][side]) for c in children[k])), complex)
                for c in children[k]:
                    if c in below:
                        x, part, first = below[c], next(parts), len(factors)
                        if part.spectral and x.shape[1]:
                            large(e[:, at:at+x.shape[1]], None, part, x)
                        else:
                            factors.append(factor(None, part, x))
                            tasks.append((e.ctypes.data+16*at, e.shape[1], e.shape[0], x.shape[1], 0, 0, 0, 0, first, first+1))
                    at += len(self.position[c][side])
        # Costly tasks first; each writes its own part of the results.
        cost = lambda t: t[2]*t[3]+sum(factors[i][4]*(factors[i][5]+t[3]) for i in range(t[8], t[9]))
        tasks, factors = np.array(sorted(tasks, key=cost, reverse=True), BLOCK), np.array(factors or [(0,)*9], FACTOR)
        with f.pool.team():
            f.pool.map(transform, sorted(transforms.values(), key=lambda item: -len(item[1])*item[0].size))
        library, blas = _library()
        self._run(len(tasks), library.skeleton_blocks, tasks.ctypes.data, len(tasks), factors.ctypes.data, blas.ctypes.data)

        def own(a):
            l, r = children[a]
            return np.block([[self.diagonal[l], steps[l].coupling @ self.radiation[r]],
                             [steps[r].coupling @ self.radiation[l], self.diagonal[r]]])
        self.diagonal = dict(zip(parents, f.pool.map(own, parents)))
        self.radiation = {k: la.block_diag(*(self.radiation[c] for c in children[k])) for k in parents}
        for table, name in ((self.rows, 'kept_rows'), (self.columns, 'kept_sources'), (self.unknowns, 'kept')):
            for k in parents:
                table[k] = np.concatenate([getattr(steps[c], name) for c in children[k]])
        self.blocks, self.expansions = blocks, expansions

    # -- solves --------------------------------------------------------------------
    B, X, G, OWN = range(4)     # equations (used up), unknowns, sources, and each thread's own workspace

    def _forward(self, program, s):
        r, k, c = len(s.rows), len(s.kept_rows), len(s.kept_sources)
        ops = program.gather(s.kept_rows, self.B, self.OWN, r)
        if r:
            ops += (program.gather(s.rows, self.B, self.OWN, 0)+program.matrix(s.tr, self.OWN, r, self.OWN, 0, -1)
                    + program.solve(s.lu, self.OWN, 0, self.OWN, 0, True)+program.scatter(s.solved, self.OWN, 0, self.X)
                    + program.matrix(s.below, self.OWN, 0, self.OWN, r, -1)+program.scatter(s.kept_rows, self.OWN, r, self.B))
        ops += program.gather(s.kept_sources, self.G, self.OWN, r)
        if len(s.sources):
            ops += (program.gather(s.sources, self.G, self.OWN, r+c)+program.matrix(s.tc, self.OWN, r+c, self.OWN, r))
        if r:
            ops += program.matrix(s.emit, self.OWN, 0, self.OWN, r)
        self.height = max(self.height, r+max(k, c+len(s.sources)))
        return ops+program.scatter(s.kept_sources, self.OWN, r, self.G)

    def _exchange(self, program, s):
        """The sibling's eliminated unknowns act on this cluster's equations."""
        c, k = len(s.partner.kept_sources), len(s.kept_rows)
        self.height = max(self.height, c+k)
        return (program.gather(s.partner.kept_sources, self.G, self.OWN, 0)+program.gather(s.kept_rows, self.B, self.OWN, c)
                + program.matrix(s.coupling, self.OWN, 0, self.OWN, c, -1)+program.scatter(s.kept_rows, self.OWN, c, self.B))

    def _backward(self, program, s):
        r, k = len(s.solved), len(s.kept)
        if not r:
            return []
        self.height = max(self.height, r+k)
        return (program.gather(s.kept, self.X, self.OWN, r)+program.gather(s.solved, self.X, self.OWN, 0)
                + program.matrix(s.back, self.OWN, r, self.OWN, 0, -1)+program.scatter(s.solved, self.OWN, 0, self.X))

    def _program(self):
        program = native.Program()
        for level in self.levels:
            program.add([self._forward(program, s) for s in level])
            program.add([self._exchange(program, s) for s in level])
        rows, unknowns, lu = self.root
        self.height = max(self.height, len(rows))
        program.add([program.gather(rows, self.B, self.OWN, 0)+program.solve(lu, self.OWN, 0, self.OWN, 0)
                     + program.scatter(unknowns, self.OWN, 0, self.X)])
        for level in self.levels[::-1]:
            program.add([self._backward(program, s) for s in level])
        return program.finish()

    def _transposed(self):
        """The same steps transposed and in reverse: X is the right-hand side, B the solution."""
        program, B, X, G, OWN = native.Program(), self.B, self.X, self.G, self.OWN
        for level in self.levels:
            program.add([program.gather(s.kept, X, OWN, len(s.solved))+program.gather(s.solved, X, OWN, 0)
                         + program.matrix(s.back.T, OWN, 0, OWN, len(s.solved), -1)+program.scatter(s.kept, OWN, len(s.solved), X)
                         for s in level if len(s.solved)])
        rows, unknowns, lu = self.root
        program.add([program.gather(unknowns, X, OWN, 0)+program.solve(lu, OWN, 0, OWN, 0, True)+program.scatter(rows, OWN, 0, B)])
        for level in self.levels[::-1]:
            # G holds what the sources receive; a cluster's own come from its sibling's equations.
            exchange, eliminate = [], []
            for s in level:
                o = s.partner
                c, k = len(s.kept_sources), len(o.kept_rows)
                exchange.append(program.gather(s.kept_sources, G, OWN, 0)+program.gather(o.kept_rows, B, OWN, c)
                                + program.matrix(o.coupling.T, OWN, c, OWN, 0, -1)+program.scatter(s.kept_sources, OWN, 0, G))
                r, k, c, d = len(s.rows), len(s.kept_rows), len(s.kept_sources), len(s.sources)
                ops = program.gather(s.kept_sources, G, OWN, r+k)
                if r:
                    ops += (program.gather(s.solved, X, OWN, 0)+program.gather(s.kept_rows, B, OWN, r)
                            + program.matrix(s.below.T, OWN, r, OWN, 0, -1)+program.matrix(s.emit.T, OWN, r+k, OWN, 0)
                            + program.solve(s.lu, OWN, 0, OWN, 0)+program.scatter(s.rows, OWN, 0, B)
                            + program.matrix(s.tr.T, OWN, 0, OWN, r, -1)+program.scatter(s.kept_rows, OWN, r, B))
                if d:
                    ops += (program.zero(OWN, r+k+c, d)+program.matrix(s.tc.T, OWN, r+k, OWN, r+k+c)
                            + program.scatter(s.sources, OWN, r+k+c, G))
                eliminate.append(ops)
                self.height = max(self.height, r+k+c+d, c+len(o.kept_rows))
            program.add(exchange); program.add(eliminate)
        return program.finish()

    def _apply(self, x, transposed):
        if transposed not in self.programs:
            self.programs[transposed] = self._transposed() if transposed else self._program()
        order = self.fmm.order
        b = np.array(x[order], complex, order='C')
        if transposed:
            np.conj(b, out=b)
        z = np.empty_like(b)
        self.programs[transposed].run(self.fmm.pool, [z, b, np.zeros_like(b)] if transposed else [b, z, np.zeros_like(b)],
                                      self.height)
        y = np.empty(x.shape, complex)
        y[order] = np.conj(z, out=z) if transposed else z
        return y

    def __call__(self, x):
        return self._apply(x, False)

    def adjoint(self, x):
        return self._apply(x, True)
