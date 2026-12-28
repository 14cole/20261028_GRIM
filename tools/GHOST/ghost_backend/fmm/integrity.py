"""The FMM's self-check: was an operator built right, and is it still the same?

``Seal``     a checksum of every array and index the products read. Each array is
             stamped by the worker that builds it. The factor verifies the seal
             before the inverse is built and before each solution is released.
``compare``  the built operator against GHOST's exact coefficients:

             * at least 48 whole rows, in different leaves as far as there are, and
               48 whole columns, in groups of three neighbors spread over the body.
               Rows are added until every leaf's source map is seen from outside,
               and columns until every leaf's test map is.
             * one random row of every other leaf (more where a leaf needs them to
               test every medium), against its whole near field and a few columns of
               every cluster it interacts with. With the whole rows, that reaches
               every near block and every translation.
             * the same for up to 24 rows at free ends, junctions and changes of the
               impedance. They have terms of their own, which random rows would miss.

             The rows and columns are drawn afresh for each operator.
``recheck``  every near coefficient against a second evaluation. ``compare`` sees a
             single wrong one only if it lies in a row or column that it drew.

What none of them can see is a fault in what both evaluations take from GHOST's
oracle: the mesh, the materials and the jump terms.
"""
import bisect
import time
import weakref
import zlib

import numpy as np
from numpy.lib.array_utils import byte_bounds

from ghost_backend.execution.errors import OperatorIntegrityError
from ghost_backend.fmm import passes
from ghost_backend.fmm.media import exact as exact_blocks, special
from ghost_backend.fmm.toeplitz import Column, Row, Toeplitz

SAMPLES = 48                # whole rows and whole columns
FEW = 4                     # columns compared per medium and interacting cluster
SEEN = 2                    # whole rows (columns) that must reach each leaf's source (test) map
PATCH = 3                   # neighboring whole columns
SPECIAL = 24                # rows at free ends, junctions and changes of the impedance (all, if there are no more)
GROUP = 16                  # neighboring leaves share an oracle call, which has a fixed cost
WIDTH = 64                  # rows or columns per FMM product
LARGE = 8192                # bytes from which the compiled checksum is used
PIECE = 8192                # unknowns per oracle call for whole rows and columns
# Limits for the sum of a row's errors over the norm, and for their root-sum-square. Rounding has random
# signs and adds up like the second, which can therefore be far stricter. Both mostly have to allow for GHOST's
# own coefficients. Where the two evaluations differ most, integrals to 13 and more digits side with the FMM:
#   - In TE, coefficients between distant places of a free-standing sheet lose digits by cancellation. Their
#     errors add up over the length of a sheet, to 1e-11 for 27,000 unknowns and 2.7e-11 for 55,000.
SUM_LIMIT, SQUARE_LIMIT = 1e-10, 2e-12
#   - GHOST integrates quadratic and cubic elements to about 4e-11 of a row's largest coefficient, and
#     ``fmm_nearfield.c`` to 1e-13. The root-sum-square is up to 2.7e-10 for a free-standing sheet in TE.
CURVED = 5e-10, 5e-10
#   - At joints and free ends, GHOST's floor under distances costs digits on elements of a few nm, for every order.
#     On the short elements around them, the rounding of coordinates shows: 1e-11 at 10 m from the origin.
JOINTS = 5e-10, 1e-10
# For the same reasons, the solutions of quadratic and cubic elements get a limit this many times wider on
# GHOST's exact rows.
COARSE = 50.
# Both evaluations of ``fmm_nearfield.c`` agree to 3e-13 of a row's and column's scale, on every shape tried.
NEAR_LIMIT = 1e-11
CHUNK = 24 << 20            # bytes of near rows evaluated again at a time


# -- checksums ----------------------------------------------------------------------
def crc(array, start=0):
    """Checksum of an array's contents, whatever its memory layout: CRC-32, or ``passes.digest`` for large arrays."""
    if array.flags.c_contiguous or not array.size:
        return _sum(array, start)
    if array.flags.f_contiguous:
        return _sum(array.T, start)
    for part in array if array.ndim > 1 else (array,):
        start = _sum(np.ascontiguousarray(part), start)
    return start


def _sum(array, start):
    return zlib.crc32(array, start) if array.nbytes < LARGE else passes.digest(array, start)


def arrays(block):
    """The arrays behind a stored block, and everything else that defines it."""
    if isinstance(block, (Row, Column)):
        inner = [arrays(p) for p in block.parts]
        return [a for part, _ in inner for a in part], (type(block).__name__, *(m for _, m in inner))
    if isinstance(block, Toeplitz):
        return [block.g, block.left, block.right], (block.shape, block.spectral, block.shared)
    return [block], (block.shape, block.dtype.str)


class Stamps:
    """Checksums taken by the workers, right after they build an array."""
    def __init__(self):
        self.known = {}

    def add(self, block):
        for a in arrays(block)[0]:
            self.known[id(a)] = a, crc(a)      # holding the array keeps its id unique
        return block


class Seal:
    def __init__(self, operator, stamps=None):
        # The operator owns its seal. A strong reference back would keep both in memory after their last use.
        self._operator, self.seconds = weakref.ref(operator), 0.
        self.records = self._measure({} if stamps is None else stamps.known)

    @property
    def operator(self):
        return self._operator()

    def _parts(self):
        """(name, layout, arrays) of everything a product reads."""
        f, tree = self.operator, self.operator.tree
        yield 'tree', (), [tree.order, tree.start, tree.stop, tree.left, tree.right, tree.parent]
        for a, ranges, block in f.near:
            found, layout = arrays(block)
            yield 'near block of leaf {}'.format(a), (ranges, layout), found
        for name, table in (('source map', f.up), ('test map', f.down)):
            for i, (level, offset, span, matrix, k) in enumerate(table):
                found, layout = arrays(matrix)
                yield '{} {} of cluster {}'.format(name, i, k), (level, offset, span, layout), found
        for i, (a, offset, columns, block, sources) in enumerate(f.m2l):
            found, layout = arrays(block)
            yield 'translations {} into cluster {}'.format(i, a), (offset, list(sources), layout), [columns, *found]
        for transposed, program in list(f.programs.items()):
            yield self._program(transposed), (), [program.phase, program.task, program.ops, *program.copies]

    @staticmethod
    def _program(transposed):
        return 'compiled {} product'.format('transposed' if transposed else 'forward')

    def _measure(self, known=None):
        started = time.perf_counter()
        parts, shared = list(self._parts()), {}
        chunks, load = [[]], 0
        for name, layout, found in parts:
            for a in found:
                if id(a) in shared:
                    continue
                shared[id(a)] = known[id(a)][1] if known and id(a) in known else None
                if shared[id(a)] is None:
                    if load > 8 << 20:
                        chunks.append([]); load = 0
                    chunks[-1].append(a); load += a.nbytes+4096
        for chunk, values in zip(chunks, self.operator.pool.map(lambda c: [crc(a) for a in c], chunks)):
            shared.update(zip(map(id, chunk), values))
        records = {name: zlib.crc32(repr((layout, [shared[id(a)] for a in found])).encode()) for name, layout, found in parts}
        self.seconds += time.perf_counter()-started
        return records

    def program(self, transposed):
        """Seal a compiled product when it is built, with the copies that only it reads."""
        started = time.perf_counter()
        program = self.operator.programs[transposed]
        spans = sorted(byte_bounds(a) for name, _, found in self._parts() if not name.startswith('compiled') for a in found if a.size)
        lows, reach, high = [s[0] for s in spans], [], 0
        for s in spans:
            high = max(high, s[1]); reach.append(high)

        def stored(a):
            low, high = byte_bounds(a)
            i = bisect.bisect_right(lows, low)-1
            return i >= 0 and reach[i] >= high
        program.copies = [a for a in program.keep if a.size and not stored(a)]
        found = [program.phase, program.task, program.ops, *program.copies]
        self.records[self._program(transposed)] = zlib.crc32(repr(((), [crc(a) for a in found])).encode())
        self.seconds += time.perf_counter()-started

    def verify(self, stage):
        now = self._measure()
        changed = [k for k in {**self.records, **now} if self.records.get(k) != now.get(k)]
        if changed:
            raise OperatorIntegrityError('The FMM operator changed {}: {}{}.'.format(
                stage, changed[0], '' if len(changed) == 1 else ' and {} more'.format(len(changed)-1)))


# -- a second evaluation of the near field ------------------------------------------
def recheck(operators, elements, pool, enforce=True):
    """Compare every stored near coefficient with ``elements``, a ``Quadrature`` of its own.

    The operators share a tree. The largest difference counts, relative to the scales of its
    row and column. A few leaves are evaluated at a time, so little memory is added.
    """
    started, tree = time.perf_counter(), operators[0].tree
    # The scales, brought to the order of the tree. They come from the stored blocks: a
    # coefficient that is far too large hides nothing but itself, and it stands out.
    scales = [(s.row[tree.order], s.column[tree.order]) for s in (f.scales() for f in operators)]
    stored = {a: (ranges, [f.near[i][2] for f in operators]) for i, (a, ranges, _) in enumerate(operators[0].near)}
    leaves, worst = sorted(stored, key=lambda a: tree.start[a]), np.zeros(len(operators))

    def difference(item):
        a, ranges, blocks = item
        known, mine = stored[a]
        if known != ranges:
            return np.full(len(operators), np.inf)
        s, e, found = int(tree.start[a]), int(tree.stop[a]), []
        for block, value, (row, column) in zip(mine, blocks, scales):
            size = abs(block-value)/row[s:e, None]
            size /= np.concatenate([column[p:q] for p, q in ranges])
            found.append(size.max())
        return np.array(found)
    bytes_ = np.cumsum([sum(b.nbytes for b in stored[a][1]) for a in leaves])
    for part in np.split(leaves, np.searchsorted(bytes_, np.arange(CHUNK, bytes_[-1], CHUNK))):
        for found in pool.map(difference, elements.near_rows(pool, leaves=part)) if len(part) else ():
            worst = np.maximum(worst, found)            # keeps a NaN, which fails the limit below
    seconds = (time.perf_counter()-started)/len(operators)
    for f, value in zip(operators, worst):
        f.near_error, f.near_check_seconds = float(value), seconds
        if enforce and not value <= NEAR_LIMIT:
            raise np.linalg.LinAlgError('A near coefficient of the FMM operator differs from its second evaluation '
                                        'by {:.1e} of its row and column.'.format(value))


# -- comparison with exact coefficients ---------------------------------------------
class _Medium:
    """Which unknowns radiate into one medium, which test it, and which clusters interact in it."""
    def __init__(self, f, up, down, translations):
        tree = f.tree
        self.radiates, self.tests = np.zeros(f.n, bool), np.zeros(f.n, bool)
        self.sources, self.targets = {}, {}          # leaf -> has a map in this medium
        for table, mask, leaves in ((f.up[up], self.radiates, self.sources), (f.down[down], self.tests, self.targets)):
            for _, _, (s, e, leaf), matrix, k in table:
                if leaf:
                    mask[s:e] = abs(matrix).max(0) > 0
                    leaves[k] = True
        self.links = {t[0]: list(t[4]) for t in f.m2l[translations]}
        self.reverse = {}
        for a, sources in self.links.items():
            for b in sources:
                self.reverse.setdefault(b, []).append(a)
        self.tree = tree

    def seen_by(self, links, leaf):
        """Tree-ordered ranges of the unknowns that a leaf meets through the FMM."""
        found, k = [], leaf
        while k >= 0:
            found += [(int(self.tree.start[b]), int(self.tree.stop[b])) for b in links.get(k, ())]
            k = int(self.tree.parent[k])
        return found


def _spread(n, rng, count=SAMPLES):
    """One position from each of ``count`` equal parts."""
    edges = np.linspace(0, n, min(count, n)+1).astype(int)
    return rng.integers(edges[:-1], edges[1:])


def _by_leaf(tree, leaves, rng):
    """``SAMPLES`` positions in as many different leaves as there are, spread over the body."""
    chosen = leaves[_spread(len(leaves), rng)]
    positions = rng.integers(tree.start[chosen], tree.stop[chosen])
    more = min(SAMPLES, len(tree.order))-len(positions)
    if more > 0:
        positions = np.r_[positions, rng.choice(np.setdiff1d(np.arange(len(tree.order)), positions), more, replace=False)]
    return positions


def _patches(n, rng):
    """``SAMPLES`` positions in groups of ``PATCH`` neighbors. They share elements, which is what GHOST's integrals cost."""
    first = _spread(n, rng, SAMPLES//PATCH)
    return np.unique(np.minimum(first[:, None]+np.arange(PATCH), n-1))


def _top_up(positions, media, leaves, links, mask, rng):
    """Add positions until every leaf's map is reached by ``SEEN`` of them (or by all there are)."""
    positions = list(dict.fromkeys(int(p) for p in positions))
    for m in media:
        useful = getattr(m, mask)
        count = np.r_[0, np.cumsum(useful)]
        for leaf in getattr(m, leaves):
            ranges = m.seen_by(getattr(m, links), leaf)
            total = sum(int(count[e]-count[s]) for s, e in ranges)
            have = sum(1 for p in positions if useful[p] and any(s <= p < e for s, e in ranges))
            if have < min(SEEN, total):
                pool = np.setdiff1d(np.concatenate([s+np.flatnonzero(useful[s:e]) for s, e in ranges]), positions)
                positions += [int(p) for p in rng.choice(pool, min(SEEN-have, len(pool)), replace=False)]
    return np.sort(np.array(positions))


def _unit(n, ids):
    e = np.zeros((n, len(ids)), complex)
    e[ids, np.arange(len(ids))] = 1.
    return e


def acceptable(comparison):
    total, square = comparison['limits']                    # a NaN fails each of these
    return (comparison['row_error'] <= total and comparison['row_error_scaled'] <= total
            and comparison['row_noise'] <= square and comparison['row_noise_scaled'] <= square)


def compare(operators, oracle, seed=None, enforce=True):
    """Compare operators that share a tree with ``oracle`` (one oracle, or the TE/TM pair).

    Gives each operator its ``sample`` and ``exact`` rows, which later test the
    solutions, and its ``comparison`` record. Raises LinAlgError on a mismatch.
    """
    started = time.perf_counter()
    seed = int(np.random.SeedSequence().entropy % 2**63) if seed is None else int(seed)
    rng, first = np.random.default_rng(seed), operators[0]
    n, tree = first.n, first.tree
    order, sides = tree.order, len(operators)
    media = [[_Medium(f, *s) for s in f.media_slices] for f in operators]
    every = [m for side in media for m in side]
    leaves = np.flatnonzero(tree.left < 0)
    leaves = leaves[np.argsort(tree.start[leaves])]
    drawn = _top_up(_by_leaf(tree, leaves, rng), every, 'sources', 'reverse', 'tests', rng)
    rows, columns = order[drawn], order[_top_up(_patches(n, rng), every, 'targets', 'links', 'radiates', rng)]

    # Whole rows and columns, in pieces that keep neighbors together.
    pieces = [order[s:s+PIECE] for s in range(0, n, PIECE)]
    whole = [np.empty((len(rows), n), complex) for _ in operators]
    tall = [np.empty((n, len(columns)), complex) for _ in operators]

    def fill(across, piece):
        values = exact_blocks(oracle, rows, piece) if across else exact_blocks(oracle, piece, columns)
        for target, value in zip(whole if across else tall, values):
            target[(slice(None), piece) if across else piece] = value
    # Python work dominates these calls, so threads would only slow each other down.
    for piece in pieces:
        fill(True, piece); fill(False, piece)

    # One row of every other leaf, or more where a single row does not test every medium.
    def covered(leaf):
        """Whether the whole rows already hold one that tests each medium which the leaf tests."""
        inside = drawn[(drawn >= tree.start[leaf]) & (drawn < tree.stop[leaf])]
        return len(inside) and all(m.tests[inside].any() or not m.tests[tree.start[leaf]:tree.stop[leaf]].any() for m in every)
    sources = getattr(oracle, 'oracles', (oracle,))
    joints, odd = (np.unique(np.concatenate([special(source, first.coordinates, loose) for source in sources]))
                   for loose in (True, False))
    limits = (SUM_LIMIT, SQUARE_LIMIT) if first.width == 2 else CURVED
    trust = np.ones((2, n))             # for the sum of a row's errors, and for their root-sum-square
    trust[:, joints] = np.minimum(1., np.divide(limits, JOINTS))[:, None]
    if len(odd) > SPECIAL:
        odd = rng.choice(odd, SPECIAL, replace=False)
    position = np.empty(n, int)
    position[order] = np.arange(n)
    odd = np.setdiff1d(position[odd], drawn)
    odd_in = {leaf: [int(p) for p in odd if tree.start[leaf] <= p < tree.stop[leaf]] for leaf in leaves}
    partial, picks = [leaf for leaf in leaves if odd_in[leaf] or not covered(leaf)], {}
    near = {a: ranges for a, ranges, _ in first.near}

    def pick(i, m, b):
        """A few columns of cluster ``b`` that radiate into medium ``m``."""
        if (i, b) not in picks:
            s, e = int(tree.start[b]), int(tree.stop[b])
            useful = s+np.flatnonzero(m.radiates[s:e])
            picks[i, b] = rng.choice(useful, min(FEW, len(useful)), replace=False)
        return picks[i, b]
    groups = []
    for g in range(0, len(partial), GROUP):
        chosen, wanted = [], np.zeros(n, bool)
        for leaf in partial[g:g+GROUP]:
            s, e = int(tree.start[leaf]), int(tree.stop[leaf])
            mine = list(odd_in[leaf])
            for m in every:
                testing = s+np.flatnonzero(m.tests[s:e])
                if len(testing) and not m.tests[mine].any():
                    mine.append(int(rng.choice(testing)))
            chosen += mine or [int(rng.integers(s, e))]
            for i, m in enumerate(every):
                k = int(leaf)
                while k >= 0:
                    for b in m.links.get(k, ()):
                        wanted[pick(i, m, b)] = True
                    k = int(tree.parent[k])
            for s, e in near.get(leaf, ()):
                wanted[s:e] = True
        groups.append((order[chosen], np.flatnonzero(wanted)))
    blocks = [exact_blocks(oracle, chosen, order[across]) for chosen, across in groups]

    for side, f in enumerate(operators):
        scales, exact = f.scales(), whole[side]
        # Whole rows bound both norms from below more closely than near blocks alone.
        size = abs(exact)
        norm = float(np.maximum(scales.norm, size.sum(1).max()))
        scaled_norm = float(np.maximum(scales.scaled_norm, ((size/scales.column).sum(1)/scales.row[rows]).max()))
        worst = dict(row_error=0., row_error_scaled=0., row_noise=0., row_noise_scaled=0.)

        def record(error, row_scale, column_scale, trust):
            """Largest sum and root-sum-square of the errors seen in a row, as they are and equilibrated.

            Nothing is scaled up from a sample to the whole row. A few harmless coefficients
            stand out by a factor of 1,000, so scaling would reject good operators at random.
            """
            for suffix, e, size in (('', error, norm), ('_scaled', error/column_scale/row_scale, scaled_norm)):
                for name, values, weight in zip(('row_error', 'row_noise'), (e.sum(1), np.sqrt((e*e).sum(1))), trust):
                    # Unlike max(), np.maximum keeps a NaN, so that it fails the limits below.
                    worst[name+suffix] = float(np.maximum(worst[name+suffix], (values*weight).max()/size))
        # Neighboring leaves share one product: their rows are added with random signs, so
        # an error in any of them shows in the sum at its full size. So does the rounding of
        # all of them, which only the root-sum-square leaves small.
        mixed = np.zeros((n, len(groups)), complex)
        signs = [rng.choice((-1., 1.), len(chosen))*trust[1, chosen]/scales.row[chosen] for chosen, _ in groups]
        for j, ((chosen, _), sign) in enumerate(zip(groups, signs)):
            mixed[chosen, j] = sign
        probes = np.concatenate((_unit(n, rows), mixed), axis=1)
        found = np.concatenate([f.adjoint(probes[:, s:s+WIDTH]).conj() for s in range(0, probes.shape[1], WIDTH)], axis=1)
        record(abs(found[:, :len(rows)].T-exact), scales.row[rows][:, None], scales.column, trust[:, rows])
        for j, ((chosen, across), sign, value) in enumerate(zip(groups, signs, blocks)):
            largest = scales.row[chosen].max()
            error = abs(found[order[across], len(rows)+j]-sign @ value[side])*largest
            record(error[None], largest, scales.column[order[across]], (0., 1.))
        for start in range(0, len(columns), WIDTH):
            part = columns[start:start+WIDTH]
            record(abs(f @ _unit(n, part)-tall[side][:, start:start+WIDTH]), scales.row[:, None], scales.column[part], trust)
        f.sample, f.exact = rows, exact
        f.comparison = dict(seed=seed, rows=len(rows), columns=len(columns), leaves=len(leaves),
                            leaf_rows=sum(len(g[0]) for g in groups), limits=limits, **worst)
    seconds = time.perf_counter()-started
    for f in operators:
        c = f.comparison
        c['seconds'] = seconds/sides
        if enforce and not acceptable(c):
            raise np.linalg.LinAlgError(
                'The FMM operator does not match the exact coefficients. Largest row error {row_error:.1e} ({row_error_scaled:.1e} '
                'equilibrated), root-sum-square {row_noise:.1e} ({row_noise_scaled:.1e}), seed {seed}.'.format(**c))
