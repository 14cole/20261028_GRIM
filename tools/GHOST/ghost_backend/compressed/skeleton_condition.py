"""Condition number of a skeleton solve, from samples.

The other 2-D backends report the 1-norm condition number of the equilibrated
matrix: rows, then columns divided by their largest entry, and balanced by
blocks of unknowns where contours meet (combined_regions.balanced_condition_scaling).
The skeleton solver stores neither the matrix nor a factor that could solve for
the vectors of their estimator. It has the true coefficients beside every leaf,
the inverse between its tracers, and random sums over the columns of the inverse.
"""
import numpy as np
from scipy.spatial import cKDTree

SAMPLE = 512        # unknowns that stand for all others in the sums beyond the leaves
OF_BLOCK = 16, 128  # fewest and most of them in a block
LIKELY = 32         # columns with the largest sums within the leaves, looked at besides the sample
LARGEST = 8         # columns whose sums are taken over all rows
CLOSEST = 4         # unknowns of every block that may hold the largest entry of a column


def balance_blocks(source):
    """First unknown of every block that the other condition estimates balance, or just 0."""
    from ghost_backend.twod.formulations.combined_regions import condition_balance_blocks
    layout = getattr(source, 'layout', None)
    blocks = condition_balance_blocks(layout) if layout is not None else None
    return np.zeros(1, int) if blocks is None else blocks


class ConditionNumber:
    """One polarization of a ``SkeletonSolver``. ``leaf`` sees the true coefficients of every leaf."""

    def __init__(self, solver, index):
        self.solver, self.index, self.n = solver, index, solver.n
        self.starts = np.asarray(balance_blocks(solver.sources[index]))
        self.sizes = np.diff(np.append(self.starts, self.n))
        self.block = np.repeat(np.arange(len(self.starts)), self.sizes)
        # A sample spread evenly along the tree in every block, and how many unknowns each stands for.
        rng, along = np.random.default_rng(self.n), solver.tree.order
        picks, stands = [], []
        for block, size in enumerate(self.sizes):
            count = min(size, np.clip(SAMPLE//len(self.sizes), *OF_BLOCK))
            mine = along[self.block[along] == block]
            picks.append(np.sort(mine[((np.arange(count)+rng.random())*size/count).astype(int)]))
            stands.append(np.full(count, size/count))
        self.picks, self.stands = np.concatenate(picks), np.concatenate(stands)
        self.row = np.ones(self.n)      # largest entries
        self.near = {}                  # leaf: columns, blocks of its rows, sums over them, largest entries

    def _sums(self, unknowns, values):
        """Sums over the rows of ``values`` (``unknowns``), by block."""
        out = np.zeros((len(self.starts), values.shape[1]))
        np.add.at(out, self.block[unknowns], values)
        return out

    def _size(self, rows, cols):
        """|A| over the largest entry of each row."""
        return np.abs(self.solver._coefficients(rows, cols, self.index))/self.row[rows][:, None]

    def leaf(self, c, rows, cols, coefficients):
        """The unknowns ``rows`` of leaf ``c`` with themselves and with those beside them, where their largest entries are."""
        size = np.abs(coefficients)
        self.row[rows] = largest = size.max(1)
        size /= largest[:, None]
        blocks = np.unique(self.block[rows])
        self.near[c] = cols, blocks, self._sums(rows, size)[blocks], size.max(0)

    def _beside(self):
        """Sums over the rows of every column by block, and their largest entries, within the leaves and beside them."""
        total, largest = np.zeros((len(self.starts), self.n)), np.zeros(self.n)
        for c in sorted(self.near):         # in any other order the last digits would differ
            at, blocks, part, peak = self.near[c]
            total[np.ix_(blocks, at)] += part
            largest[at] = np.maximum(largest[at], peak)
        return total, largest

    def _columns(self, cols, beside):
        """Sums over the rows of ``cols`` (sorted) by block, those beyond the leaves sampled, and their largest entries."""
        leaf_of = self.solver.leaf_of
        far = self._size(self.picks, cols)
        of = leaf_of[self.picks]
        for c in np.unique(of):
            far[np.ix_(of == c, np.isin(cols, self.near[c][0]))] = 0
        total = self._sums(self.picks, self.stands[:, None]*far)+beside[0][:, cols]
        largest = np.maximum(far.max(0), beside[1][cols])
        # Where the rows of one block are much smaller than those of another, a column whose own
        # block is weak has its largest entry there, several panels away.
        xy = self.solver.xy
        close = np.hstack([start+cKDTree(xy[start:start+size]).query(xy[cols], np.arange(1, min(CLOSEST, size)+1))[1]
                           for start, size in zip(self.starts, self.sizes)])
        of = leaf_of[cols]
        for c in np.unique(of):
            at = np.flatnonzero(of == c)
            largest[at] = np.maximum(largest[at], self._size(np.unique(close[at]), cols[at]).max(0))
        return total/largest, largest

    def _weights(self):
        """How many unknowns every tracer (row) stands for in the column of |A^-1| of every tracer.

        The inverse has a sharp peak around the unknown of the column. A tracer in it could
        stand for far too many, so those within a panel length stand for no more than there are.
        """
        solver, mine = self.solver, self.solver.tracers
        xy, reach, weight = solver.xy, solver.longest[mine], solver.weight
        close = np.hypot(*(xy[mine][:, None]-xy[mine]).transpose(2, 0, 1)) <= reach
        np.fill_diagonal(close, False)
        there = np.array([cKDTree(xy[start:start+size]).query_ball_point(xy[mine], reach, return_length=True)
                          for start, size in zip(self.starts, self.sizes)])
        there[self.block[mine], np.arange(len(mine))] -= 1      # itself
        known = self._sums(mine, close*weight)
        out = weight*np.where(close, np.minimum(there/np.where(known > 0, known, 1), 1)[self.block[mine]], 1)
        np.fill_diagonal(out, 1)
        return out

    def _balance(self, sums):
        """Factors of the rows and columns of the blocks that make their ``sums`` alike."""
        rows, cols = np.ones((2, len(sums)))
        if len(sums) > 1:
            for _ in range(50):
                for scale, total in ((rows, lambda: (sums*cols).sum(1)*rows), (cols, lambda: (rows[:, None]*sums).sum(0)*cols)):
                    change = np.sqrt(total()/self.sizes)
                    scale /= np.where(change > 0, change, 1)
        return rows, cols

    def estimate(self, inverse, sums):
        """(condition number, largest sum over a column of |A|).

        Both norms are the largest sums over columns. Those of |A| are taken over
        all rows for the ``LARGEST`` among the sample, the tracers and the
        ``LIKELY``. For |A^-1| only the columns of the tracers are known: their
        sums come from weighted tracers (``inverse``, tracer by tracer in the
        units of the solver). If there is one block, they are raised where the
        tracers have missed large rows: the random ``sums`` over all rows give the
        2-norm of the same columns, at least that of the rows of the tracers. The
        few sums scatter, so they never lower the result.
        """
        solver, mine, block = self.solver, self.solver.tracers, self.block
        beside, seen = self._beside(), np.union1d(self.picks, mine)
        total, largest = self._columns(seen, beside)
        picks, tracers = (np.searchsorted(seen, x) for x in (self.picks, mine))
        rows, cols = self._balance(self._sums(self.picks, (self.stands*total[:, picks]).T).T)

        def first(sums, unknowns, count):
            return unknowns[np.argsort(-cols[block[unknowns]]*(rows @ sums), kind='stable')[:count]]
        likely = np.setdiff1d(first(beside[0]/beside[1], solver.identity, LIKELY), seen)
        if len(likely):
            total, seen = np.hstack([total, self._columns(likely, beside)[0]]), np.r_[seen, likely]
        top = np.sort(first(total, seen, LARGEST))
        size = self._size(np.arange(self.n), top)
        norm = (cols[block[top]]*(rows[block] @ size)/size.max(0)).max()

        weight = self._weights()
        row, col = solver.unit[self.index][:, mine]
        scaled = weight*np.abs(inverse)*(largest[tracers]/col)[:, None]*(self.row[mine]/row)
        if len(self.sizes) == 1:
            square = np.abs(inverse)**2
            known, guess = square.sum(0), (weight*square).sum(0)
            found = np.maximum(np.mean(np.abs(sums)**2, axis=0), known)
            scaled *= np.sqrt(np.maximum(found/np.where(guess > 0, guess, 1), 1))
        other = ((1/cols @ self._sums(mine, scaled))/rows[block[mine]]).max()
        return float(norm*other), float(norm)
