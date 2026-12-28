"""A fast multipole operator for GHOST's 2-D Galerkin systems.

    A x = near x  +  sum over media  Test^T  L2L* M2L M2M*  Source x

Coefficients between neighboring clusters are stored exactly. Everything else goes through
nested cylindrical expansions, whose translations are stored as Toeplitz generators. Every step
is a product with a small matrix, so many angles at once are matrix-matrix work.
"""
import time
from types import SimpleNamespace

import numpy as np

from ghost_backend.execution.memory_budget import register
from ghost_backend.fmm import passes
from ghost_backend.fmm.factor import factored
from ghost_backend.fmm.integrity import COARSE, Seal, Stamps


class FMMOperator:
    """One polarization's operator, in the interface of ``compressed.hmatrix.HMatrixOperator`` that a solve uses."""
    compressed_operator = True
    factor_class = staticmethod(factored)
    replacement = None          # reason -> Compressed's own operator for the same system
    reserved_partner_bytes = 0
    bytes = 0
    seal = _scales = None
    comparison = near_error = None      # results of integrity.py
    near_check_seconds = 0.

    def __init__(self, oracle, coordinates, media, near, expansions, leaves, side, pool, *, stamps=None, width=2):
        """``near``: [(leaf, column ranges, block)]. ``expansions`` and its ``leaves``' matrices serve every
        polarization, of which this is number ``side``. ``width``: nodes per element."""
        started = time.perf_counter()
        self.oracle, self.coordinates, self.media, self.n = oracle, coordinates, media, oracle.n
        self.evidence = {}
        self.tree, self.order, self.near, self.pool = expansions.tree, expansions.tree.order, near, pool
        self.width, self.slack = width, 1. if width == 2 else COARSE
        self.programs, self.spectra = {}, {}
        stamps = stamps or Stamps()
        self.up, self.down, self.m2l, self.media_slices, self.sizes = [], [], [], [], [0, 0]
        self.levels = [np.flatnonzero(self.tree.level == d) for d in range(self.tree.level.max()+1)]
        for i in range(len(media)):
            before = len(self.up), len(self.down), len(self.m2l)
            self._medium(i, expansions, {s: leaves.get((i, side, s), {}) for s in (0, 1)}, stamps.add)
            self.media_slices.append(tuple(map(slice, before, (len(self.up), len(self.down), len(self.m2l)))))
        self.up_levels = [[t for t in self.up if t[0] == d] for d in range(len(self.levels))]
        self.down_levels = [[t for t in self.down if t[0] == d] for d in range(len(self.levels))]
        register(self)
        self.bytes = sum(self.storage().values())
        self.seal = Seal(self, stamps)
        self.far_seconds, self.near_seconds = time.perf_counter()-started, 0.

    def _medium(self, i, expansions, leaves, stamp):
        """The maps between unknowns and expansions of medium ``i``, and the translations between clusters."""
        tree, kept, matrices, offsets = self.tree, ({}, {}), ({}, {}), ({}, {})
        for side in (0, 1):             # 0 tests, 1 radiates
            matrices[side].update(leaves[side])
            kept[side].update({k: expansions.states[i][side][k] for k in leaves[side]})
            expansions.merges(i, side, kept[side], matrices[side], stamp)
            # Siblings are adjacent, so a parent reads both without copying.
            for level in self.levels:
                for k in level:
                    if k in kept[side]:
                        offsets[side][k] = self.sizes[side], len(kept[side][k])
                        self.sizes[side] += len(kept[side][k])
        for table, side in ((self.up, 1), (self.down, 0)):
            table += [self._transfer(offsets[side], k, matrix) for k, matrix in matrices[side].items()]
        decay, pairs = -complex(self.media[i].k).imag, []
        for a, partners in tree.far.items():
            sources = [b for b in partners if b in kept[1] and decay*(np.linalg.norm(
                tree.center[a]-tree.center[b])-tree.disk[a]-tree.disk[b]) < 40.] if a in kept[0] else []
            if sources:
                pairs.append((a, sources))

        def keep(item):
            (a, sources), block = item
            columns = np.concatenate([np.arange(offsets[1][b][0], sum(offsets[1][b])) for b in sources])
            return a, offsets[0][a], stamp(columns), stamp(block), sources
        self.m2l += self.pool.map(keep, zip(pairs, expansions.translations(i, kept, pairs)))

    def _transfer(self, offsets, k, matrix):
        """(level, rows of the expansion, unknowns or rows of the children, matrix, cluster)"""
        tree = self.tree
        if tree.left[k] < 0:
            span = (int(tree.start[k]), int(tree.stop[k]), True)
        else:
            children = [offsets[c] for c in (tree.left[k], tree.right[k]) if c in offsets]
            span = (children[0][0], sum(children[-1]), False)
        return int(tree.level[k]), offsets[k], span, matrix, k

    def storage(self):
        return dict(near=sum(v.nbytes for _, _, v in self.near),
                    transfer=sum(t[3].nbytes for t in self.up+self.down),
                    translation=sum(t[3].nbytes+t[2].nbytes for t in self.m2l))

    def ranks(self):
        r = [t[1][1] for t in self.up+self.down]
        return dict(median=float(np.median(r)), max=int(max(r))) if r else dict(median=0., max=0)

    def scales(self):
        """Row and column scales, both norms, and the near blocks in the solver's ordering.

        Near coefficients alone bound both norms from below, which can only overstate a
        backward error. The equilibrated norm matters when trace and flux rows differ by
        orders of magnitude.
        """
        if self._scales is None:
            order, tree = self.order, self.tree
            near = [(order[tree.start[k]:tree.stop[k]], np.concatenate([order[s:e] for s, e in ranges]), block)
                    for k, ranges, block in self.near]
            row, column = np.empty(self.n), np.zeros(self.n)
            norm = scaled = 0.
            for i, j, block in near:
                magnitude = abs(block)
                norm = float(np.maximum(norm, magnitude.sum(1).max()))          # unlike max(), it keeps a NaN
                row[i] = magnitude.max(1)
                column[j] = np.maximum(column[j], (magnitude/row[i, None]).max(0))
            for i, j, block in near:
                scaled = float(np.maximum(scaled, ((abs(block)/column[j]).sum(1)/row[i]).max()))
            self._scales = SimpleNamespace(near=near, row=row, column=column, norm=norm, scaled_norm=scaled)
        return self._scales

    def load(self):
        return self

    def __len__(self):
        return self.n

    @property
    def shape(self):
        return self.n, self.n

    def __matmul__(self, x):
        x = np.asarray(x)
        return passes.product(self, x.reshape(self.n, -1), order=self.order).reshape(x.shape)

    def adjoint(self, x):
        """A^H @ x, for condition estimates and the self-check."""
        x = np.conj(np.asarray(x))
        y = passes.product(self, x.reshape(self.n, -1), True, self.order)
        return np.conj(y, out=y).reshape(x.shape)
