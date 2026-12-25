"""What an FMM solve will need, and how far it may go.

``forecast`` returns the numbers of ``hmatrix.forecast_storage`` for the FMM, so that GHOST's
admission, angle batches and storage caps work alike for both operators. It sees only the
geometry. The near field and the expansions follow from the cluster tree. The ranks of the
inverse come from a fit to finished ones.

``Allowance`` holds an operator and its inverse to GHOST's cap while they are built.
"""
import math

import numpy as np

from ghost_backend.compressed import runtime
from ghost_backend.execution import memory_budget
from ghost_backend.fmm.expansions import Expansions
from ghost_backend.fmm.integrity import CHUNK
from ghost_backend.fmm.tree import tree_of
from ghost_backend.twod.operators import get_assembly_threads

MIB = 1 << 20
# Skeleton rank of a cluster, for each density at a point: a constant plus so much per electrical radius.
# The two halves of a body need about half as much. A wave counts as absorbed at 1e-10 of its size.
RANK, HALF, ABSORBED = (60., 1.2), .5, 23.


class Allowance:
    """GHOST's cap on what one polarization's operator and inverse keep, and its live memory check."""
    def __init__(self, base=0):
        self.limit, self.base = runtime.hmatrix_storage_budget(), base

    def __call__(self, kept, coming=0):
        """``kept`` bytes are to stay beside the ``base``, and ``coming`` ones are allocated next."""
        runtime.checkpoint()                # a canceled solve ends here
        if self.base+kept > self.limit:
            raise MemoryError('The FMM needs more than the {:.0f} MiB that GHOST allows for stored matrices.'.format(
                self.limit/MIB))
        if coming:
            with memory_budget.construction_allocation(coming, 'FMM operator'):
                pass


def near_bytes(tree):
    size = tree.stop-tree.start
    return 16*sum(int(size[a])*int(size[partners].sum()) for a, partners in tree.near.items())


def _inverse(tree, density, waves, modes):
    """(retained, peak while building, largest rank) of ``inverse.Skeleton``."""
    size, retained, peak, largest = tree.stop-tree.start, 0, 0, 0
    active, below = {}, 0
    levels = [np.flatnonzero(tree.level == d) for d in range(tree.level.max()+1)]
    for level in levels[:0:-1]:
        kept = {}
        for c in level:
            n = active.get(c, int(size[c]))
            reach = max(abs(k)*min(tree.disc[c], ABSORBED/max(-k.imag, 1e-300)) for k in waves)
            rank = RANK[0]+RANK[1]*reach*(HALF if tree.level[c] == 1 else 1.)
            q = kept[c] = min(n, math.ceil(density*rank))
            largest = max(largest, q)
            retained += 16*((n-q)**2+5*q*(n-q)+q*q)+64*n
        above = [int(tree.parent[c]) for c in level[::2]]
        active = {p: kept[tree.left[p]]+kept[tree.right[p]] for p in above}
        blocks = 16*sum(active[a]*(sum(active[b] for b in tree.adjacent[a])+modes[a]) for a in above)
        # Both levels' blocks exist while one is made from the other. The lowest level's are the near field.
        peak, below = max(peak, retained+below+blocks), blocks
    root = 16*active.get(0, len(tree.order))**2
    return retained+root, max(peak, retained+2*root), largest


def forecast(coordinates, radius, waves):
    """The numbers of ``hmatrix.forecast_storage`` for one polarization's FMM and its direct inverse."""
    tree, density = tree_of(coordinates, radius)
    n, size = len(coordinates), tree.stop-tree.start
    expansions = Expansions(tree, waves)
    maps = translations = 0
    modes = np.zeros(len(size), int)
    for tests, sources in expansions.states:
        for side in (tests, sources):
            for c, e in side.items():
                modes[c] += len(e)
                maps += 16*len(e)*int(size[c]) if tree.left[c] < 0 else 32*sum(
                    len(side[b])+len(e) for b in (tree.left[c], tree.right[c]) if b in side)
        translations += sum(32*(len(tests[a])+len(sources[b])) for a, partners in tree.far.items() for b in partners)
    near = near_bytes(tree)
    operator = near+maps+translations+256*n
    inverse, peak, rank = _inverse(tree, density, expansions.media, modes)
    # The second evaluation of the near field, the sampled rows and columns, and the threads' own buffers.
    workspace = 2*min(CHUNK, near)+16*1024*n+16*MIB*get_assembly_threads()
    return dict(method='fmm_model', operator_bytes=int(operator), operator_allowance_bytes=int(operator),
                inverse_bytes=int(inverse), inverse_peak_bytes=int(peak), assembly_workspace_bytes=int(workspace),
                assembly_sample_workspace_bytes=0, adaptive_sample_growth_admitted=False,
                coefficients=2*near//16, retained_entries=int(operator)//16, inverse_rank=int(rank))
