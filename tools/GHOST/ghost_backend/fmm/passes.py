"""Products with many angles at once, as programs for ``fmm_passes.c``.

``Program`` turns the blocks of an operator or of its inverse into a flat list of operations
that point at the arrays Python already holds, so nothing is copied. Every thread of a pool
enters the C function with that list and takes tasks from it.
"""
import ctypes as ct

import numpy as np
from scipy import fft

from ghost_backend.fmm import libraries
from ghost_backend.fmm.toeplitz import Column, Row, Toeplitz

OP = np.dtype([(k, 'i8') for k in ('kind', 'rows', 'cols', 'transposed', 'stride', 'length', 'source', 'source_row',
                                   'target', 'target_row', 'a', 'left', 'right', 'permutation', 'sign')])
DENSE, TOEPLITZ, TOEPLITZ_FFT, SOLVE, GATHER, SCATTER, ZERO, FORWARD, ABSORB, BACKWARD = range(10)


def digest(array, start=0):
    """Checksum of a contiguous array."""
    return libraries.passes().ghost_fmm_digest(array.ctypes.data, array.nbytes, start)


def sizes(pool, x, r, row, column):
    """Per angle, the largest |x|, |x| column, |r| and |r| / row."""
    n, m = x.shape
    x, r = (np.ascontiguousarray(a, complex) for a in (x, r))
    assert row.dtype == column.dtype == float and row.flags.c_contiguous and column.flags.c_contiguous
    entry, edges = libraries.passes().ghost_fmm_sizes, np.linspace(0, n, 4*pool.workers+1).astype(int).tolist()

    def part(i):
        s, e, out = edges[i], edges[i+1], np.zeros((4, m))
        entry(x.ctypes.data+16*m*s, r.ctypes.data+16*m*s, row.ctypes.data+8*s, column.ctypes.data+8*s, e-s, m, out.ctypes.data)
        return out
    return np.sqrt(np.max(pool.map(part, range(len(edges)-1)), axis=0))


class Program:
    """Phases of independent tasks over numbered buffers."""
    def __init__(self):
        self.phases, self.keep = [], []
        self.copies = []            # kept arrays that are not the operator's own (integrity.py)

    def matrix(self, block, source, source_row, target, target_row, sign=1):
        """Operations for target += block @ source."""
        if isinstance(block, (Row, Column)):
            ops, at = [], 0
            for part in block.parts:
                if isinstance(block, Row):
                    ops += self.matrix(part, source, source_row+at, target, target_row, sign); at += part.shape[1]
                else:
                    ops += self.matrix(part, source, source_row, target, target_row+at, sign); at += part.shape[0]
            return ops
        rows, cols = block.shape
        if isinstance(block, Toeplitz):
            assert sign == 1
            arrays = [np.ascontiguousarray(block.g, complex), np.ascontiguousarray(block.left, float),
                      np.ascontiguousarray(block.right, float)]
            self.keep += arrays
            return [(TOEPLITZ_FFT if block.spectral else TOEPLITZ, rows, cols, 0, 0,
                     fft.next_fast_len(rows+cols-1, real=True), source, source_row, target, target_row,
                     *(a.ctypes.data for a in arrays), 0, sign)]
        if block.dtype != np.complex128 or not (block.strides[1] == block.itemsize or block.strides[0] == block.itemsize):
            block = np.ascontiguousarray(block, complex)
        self.keep.append(block)
        down, across = (s//block.itemsize for s in block.strides)
        transposed = across != 1 and cols > 1
        stride = max(across, rows) if transposed else max(down, cols)
        return [(DENSE, rows, cols, int(transposed), stride, 0, source, source_row, target, target_row,
                 block.ctypes.data, 0, 0, 0, sign)]

    def solve(self, lu, source, source_row, target, target_row, transposed=False):
        self.keep.append(lu)
        n = len(lu.lu)
        return [(SOLVE, n, n, int(transposed), n, 0, source, source_row, target, target_row, lu.lu.ctypes.data, 0, 0,
                 lu.permutation.ctypes.data, 0)]

    def gather(self, ids, source, target, target_row):
        """target[target_row:] = source[ids]."""
        self.keep.append(ids)
        return [(GATHER, len(ids), 1, 0, 0, 0, source, 0, target, target_row, 0, 0, 0, ids.ctypes.data, 0)]

    def scatter(self, ids, source, source_row, target):
        """target[ids] = source[source_row:]."""
        self.keep.append(ids)
        return [(SCATTER, len(ids), 1, 0, 0, 0, source, source_row, target, 0, 0, 0, 0, ids.ctypes.data, 0)]

    def zero(self, target, target_row, rows):
        return [(ZERO, rows, 1, 0, 0, 0, 0, 0, target, target_row, 0, 0, 0, 0, 0)]

    def add(self, tasks):
        """One phase; its tasks must write disjoint rows. Costly tasks go first."""
        cost = lambda ops: sum(o[1]*o[2] if o[0] != TOEPLITZ_FFT else 20*o[5] for o in ops)
        self.phases.append(sorted((t for t in tasks if t), key=cost, reverse=True))

    def add_by_target(self, ops, tasks=()):
        """One phase in which operations that write the same rows share a task. ``tasks``: more of them, already grouped."""
        found = dict(tasks)
        for o in ops:
            found.setdefault((o[8], o[9]), []).append(o)
        self.add(found.values())

    def translations(self, blocks, transposed, stored, spectra, own):
        """([(tasks that transform the sources, {(buffer, row): operations} of the targets)], rows of two buffers).

        ``blocks``: [(group, Toeplitz matrix, source buffer, its row, target buffer, its row)]. The blocks of a
        group share one transform length, and all of one source or target share its scaling and its transform.
        ``transposed`` applies the transposes. ``stored`` keeps the matrices' spectra for both directions.
        Groups follow one another where that needs no larger buffer ``spectra`` than the largest of them.
        """
        one, other = ('left', 'right') if transposed else ('right', 'left')
        groups = {}
        for group, *rest in blocks:
            groups.setdefault(group, []).append(rest)
        rows, rounds = {}, []
        for group, found in groups.items():
            n = fft.next_fast_len(max(sum(block.shape) for block, *_ in found)-1, real=True)
            rows[group] = n, n*len({(source, row) for _, source, row, *_ in found})
        most = max((r for _, r in rows.values()), default=0)
        for group in sorted(groups, key=lambda g: -rows[g][1]):
            free = next((r for r in rounds if r[0]+rows[group][1] <= most), None)
            if free is None:
                rounds.append(free := [0, {}, {}])
            n, (_, sources, targets) = rows[group][0], free
            for block, source, row, target, place in groups[group]:
                if (source, row, n) not in sources:
                    scale = np.ascontiguousarray(getattr(block, one), float)
                    self.keep.append(scale)
                    sources[source, row, n] = [(FORWARD, 20, len(scale), 0, 0, n, source, row, spectra, free[0],
                                                0, 0, scale.ctypes.data, 0, 0)]
                    free[0] += n
                if (id(block), n) not in stored:
                    stored[id(block), n] = block, block.symbol(n)
                spectrum = stored[id(block), n][1]
                self.keep.append(spectrum)
                targets.setdefault((target, place), {}).setdefault((group, n), (block, []))[1].append(
                    (ABSORB, n, 4, int(transposed), 0, n, spectra, sources[source, row, n][0][9], own, 0,
                     spectrum.ctypes.data, 0, 0, 0, 1))
        result = []
        for _, sources, targets in rounds:
            tasks = {}
            for (target, place), found in targets.items():
                ops = tasks[target, place] = []
                for (_, n), (block, products) in found.items():
                    scale = np.ascontiguousarray(getattr(block, other), float)
                    self.keep.append(scale)
                    ops += self.zero(own, 0, n)+products+[(BACKWARD, len(scale), 20, 0, 0, n, own, 0, target, place,
                                                           0, scale.ctypes.data, 0, 0, 1)]
            result.append((list(sources.values()), tasks))
        return result or [([], {})], most, max((n for n, _ in rows.values()), default=0)

    def finish(self):
        tasks = [t for phase in self.phases for t in phase]
        self.phase = np.cumsum([0]+[len(phase) for phase in self.phases], dtype='i8')
        self.task = np.cumsum([0]+[len(t) for t in tasks], dtype='i8')
        self.ops = np.array([o for t in tasks for o in t], OP)
        del self.phases
        return self

    def run(self, pool, buffers, own=0):
        """Run on the pool's threads; each BLAS call stays on its own thread.

        The number after the last buffer stands for ``own`` rows that each thread has to itself.
        """
        entry, gemm, trsm = libraries.passes().ghost_fmm_run, libraries.blas('zgemm'), libraries.blas('ztrsm')
        addresses = (ct.c_void_p*len(buffers))(*(b.ctypes.data for b in buffers))
        assert all(b.flags.c_contiguous and b.dtype == np.complex128 for b in buffers)
        counters = np.zeros(2*len(self.phase), 'i8')
        call = lambda _=0: entry(len(self.phase)-1, self.phase.ctypes.data, self.task.ctypes.data, self.ops.ctypes.data,
                                 addresses, len(buffers), own, buffers[0].shape[1], counters.ctypes.data, gemm, trsm)
        with pool.team():
            failed = list(pool.executor.map(call, range(pool.workers))) if pool.executor else [call()]
        if any(failed):
            raise MemoryError('The compiled traversal could not allocate its workspace.')


# Buffers of a traversal: tree-ordered input, outgoing and incoming expansions, output,
# transformed outgoing expansions, and each thread's own transformed incoming one.
X, OUT, IN, Y, SPECTRA, OWN = range(6)
WIDTH = 32


def _transfers(f, program, transposed):
    """Per-level operations that gather outgoing and spread incoming expansions."""
    up, down = (f.down_levels, f.up_levels) if transposed else (f.up_levels, f.down_levels)
    rise = [[o for _, (at, _), (s, _, leaf), matrix, _ in level
             for o in program.matrix(matrix, X if leaf else OUT, s, OUT, at)] for level in up]
    fall = [[o for _, (at, _), (s, _, leaf), matrix, _ in level
             for o in program.matrix(matrix.T, IN, at, Y if leaf else IN, s)] for level in down]
    return rise, fall


def _translations(f, program, items, transposed):
    """(operations, Toeplitz blocks that share transforms), see ``Program.translations``."""
    ops, shared, sizes = [], [], {t[1][0]: t[1][1] for t in f.up}
    group = {t[1][0]: (i, t[0]) for i, (up, _, _) in enumerate(f.media_slices) for t in f.up[up]}
    for (at, _), columns, block in items:
        start, index = 0, 0
        while start < len(columns):
            source = int(columns[start]); size = sizes[source]
            part = block.parts[index]
            ends = (OUT, at, IN, source) if transposed else (OUT, source, IN, at)
            if part.shared:
                shared.append((group[source], part, *ends))
            else:
                ops += program.matrix(part.T if transposed else part, *ends)
            start += size; index += 1
    return ops, shared


def _traversal(f, items, near, transposed):
    """Up the tree, across it and down again. ``near``: (row, column, block), each beginning with a leaf."""
    program = Program()
    rise, fall = _transfers(f, program, transposed)
    for level in reversed(rise):
        program.add_by_target(level)
    ops, shared = _translations(f, program, items, transposed)
    rounds, program.spectra, program.own = program.translations(shared, transposed, f.spectra, SPECTRA, OWN)
    for row, column, block in near:
        ops += program.matrix(block.T, X, row, Y, column) if transposed else program.matrix(block, X, column, Y, row)
    for i, (forward, tasks) in enumerate(rounds, 1):
        program.add(forward)
        # The other blocks fill up the last round, which has the fewest targets.
        program.add_by_target(ops if i == len(rounds) else [], tasks)
    for level in fall:
        program.add_by_target(level)
    return program.finish()


def _traverse(f, program, x, transposed, order=None):
    """``WIDTH`` angles at a time, so that the expansions, which outnumber the unknowns, need little memory."""
    first, second = f.sizes if transposed else f.sizes[::-1]
    count, width = x.shape[1], min(WIDTH, x.shape[1])
    result = np.empty((f.n, count), complex)
    order = slice(None) if order is None else order
    sizes = f.n, first, second, f.n, program.spectra
    buffers = [np.empty(rows*width, complex) for rows in sizes]
    for s in range(0, count, width):
        angles = min(width, count-s)
        part = [b[:rows*angles].reshape(rows, angles) for b, rows in zip(buffers, sizes)]
        part[X][:] = x[order, s:s+width]
        for b in part[OUT:SPECTRA]:
            b[:] = 0
        program.run(f.pool, part, program.own)
        result[order, s:s+width] = part[Y]
    return result


def product(f, x, transposed=False, order=None):
    """A @ x, or A.T @ x, in tree order, or with ``order`` in the solver's."""
    if transposed not in f.programs:
        tree, near = f.tree, []
        stops = {int(tree.start[k]): int(tree.stop[k]) for k in range(len(tree.start)) if tree.left[k] < 0}
        for a, ranges, block in f.near:
            column, row = 0, int(tree.start[a])
            for s, e in ranges:
                while s < e:            # leaf by leaf, so that transposed writes match the falls
                    stop = stops[s] if transposed else e
                    near.append((row, s, block[:, column:column+stop-s]))
                    column += stop-s; s = stop
        f.programs[transposed] = _traversal(f, [t[1:4] for t in f.m2l], near, transposed)
        if f.seal is not None:
            f.seal.program(transposed)
    return _traverse(f, f.programs[transposed], x, transposed, order)
