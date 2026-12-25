"""What a ``direct`` solve will need, and how far it may go.

``forecast`` stands in for ``hmatrix.forecast_storage`` while the FMM is installed, so that
GHOST's own admission, angle batches and storage caps work with the FMM's numbers. It sees only
the geometry. The near field and the expansions follow from the cluster tree. The ranks of the
inverse come from a fit to finished ones.

``Allowance`` holds an operator and its inverse to GHOST's cap while they are built, and
``admit`` prices GHOST's own operator before it takes over from the FMM.
"""
import ctypes
import math
from types import SimpleNamespace

import numpy as np

from ghost_backend.compressed import runtime
from ghost_backend.execution import cpu, memory_budget
from ghost_backend.twod.operators import get_assembly_threads
from farfield import Expansions
from fmm import SEPARATION, Tree
from integrity import CHUNK

MIB = 1 << 20
# Skeleton rank of a cluster, for each density at a point: a constant plus so much per electrical radius.
# The two halves of a body need about half as much. A wave counts as absorbed at 1e-10 of its size.
RANK, HALF, ABSORBED = (60., 1.2), .5, 23.
M_ARENA_MAX = -8            # of glibc's malloc.h
CROSSOVER = 5000            # unknowns of the largest first mesh from which Automatic takes the FMM instead of Dense


def tree_of(coordinates, radius, settings):
    """(cluster tree of a solve, densities per point). The leaf size counts points, which densities share."""
    density = len(coordinates)/len(np.unique(np.round(coordinates, 12), axis=0))
    return (Tree(coordinates, radius, int(round(settings['leaf']*density)), SEPARATION, settings['skeleton']),
            density)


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


def share_one_heap():
    """Have the C library serve every thread from one heap, for the rest of this process.

    glibc gives each thread a heap of its own, and ``malloc_trim``, with which GHOST returns freed memory
    between stages, leaves the free end of those heaps in memory. A solve starts several groups of threads,
    so a hundred MiB and more stay behind. The one common heap is trimmed completely, and with blocks as
    large as these its lock costs no time. Other C libraries, Windows' included, are left alone.
    """
    try:
        library = ctypes.CDLL(None)
        library.gnu_get_libc_version
        return bool(library.mallopt(M_ARENA_MAX, 1))
    except (AttributeError, OSError, TypeError):
        return False


def near_bytes(tree):
    size = tree.stop-tree.start
    return 16*sum(int(size[a])*int(size[partners].sum()) for a, partners in tree.near.items())


def _inverse(tree, density, waves, modes):
    """(retained, peak while building, largest rank) of ``skeleton.Skeleton``."""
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


def forecast(coordinates, radius, waves, settings):
    """The numbers of ``hmatrix.forecast_storage`` for one polarization's FMM and its direct inverse."""
    tree, density = tree_of(coordinates, radius, settings)
    n, size = len(coordinates), tree.stop-tree.start
    media = [SimpleNamespace(k=complex(k)) for k in waves]
    # The number of quadrature points per element, which ``points`` skips, does not change what is stored.
    states = Expansions(SimpleNamespace(tree=tree, media=[media]), settings['fmm_tolerance'], points=1).states
    maps = translations = 0
    modes = np.zeros(len(size), int)
    for tests, sources in states:
        for side in (tests, sources):
            for c, e in side.items():
                modes[c] += len(e)
                maps += 16*len(e)*int(size[c]) if tree.left[c] < 0 else 32*sum(
                    len(side[b])+len(e) for b in (tree.left[c], tree.right[c]) if b in side)
        translations += sum(32*(len(tests[a])+len(sources[b])) for a, partners in tree.far.items() for b in partners)
    near = near_bytes(tree)
    operator = near+maps+translations+256*n
    inverse, peak, rank = _inverse(tree, density, [m.k for m in media], modes)
    # The second evaluation of the near field, the sampled rows and columns, and the threads' own buffers.
    workspace = 2*min(CHUNK, near)+16*1024*n+16*MIB*get_assembly_threads()
    return dict(method='fmm_model', operator_bytes=int(operator), operator_allowance_bytes=int(operator),
                inverse_bytes=int(inverse), inverse_peak_bytes=int(peak), assembly_workspace_bytes=int(workspace),
                assembly_sample_workspace_bytes=0, adaptive_sample_growth_admitted=False,
                coefficients=2*near//16, retained_entries=int(operator)//16, inverse_rank=int(rank))


def rank_forecast(original, result, budget, diagnostics=None):
    """GHOST's Automatic choice, with the FMM before Dense from ``CROSSOVER`` unknowns where both fit.

    GHOST itself prefers Dense below 6,000 unknowns if the forecast is that of an FMM, and below 10,000 with its hierarchical matrix.
    """
    decision = {}
    ranked = original(result, budget, diagnostics=decision)
    largest = max(result['meshes'], key=lambda row: row['unknowns']) if result.get('meshes') else {}
    model = (largest.get('resources') or {}).get('hmatrix_storage') or {}
    if (result.get('automatic_policy') and model.get('method') == 'fmm_model' and largest['unknowns'] >= CROSSOVER
            and ranked[0] == 'dense' and 'compressed' in ranked):
        ranked = ['compressed', *(mode for mode in ranked if mode != 'compressed')]
        decision.update(selected='compressed', preferred='compressed', dense_limit=CROSSOVER,
                        preference_changed_winner=decision.get('cost_winner') != 'compressed')
    if diagnostics is not None:
        diagnostics.clear()
        diagnostics.update(decision)
    return ranked


def admit(oracle):
    """None if GHOST's own hierarchical operator fits as well, else why not.

    The solve was admitted with the FMM's forecast. Its place is taken by GHOST's own one here.
    """
    from ghost_backend.compressed.memory import GIB
    from ghost_backend.compressed.worker_pool import retained_bytes
    from ghost_backend.twod import solver
    state = cpu.current_state()
    resources = dict(getattr(state, 'current_resources', None) or {})
    model = (resources.get('hmatrix_storage') or {}).get('compressed')
    if model is None:                       # it was admitted as Compressed in the first place
        return None
    resources['hmatrix_storage'] = model
    count = max(1, state.n_rhs)
    live = solver._process_rss_bytes()+retained_bytes()
    plan = runtime.planned_forecast(resources['nodes'], oracle.n, count, min(cpu.configured_batch_size(), count),
                                    get_assembly_threads(), resources, live_residency_bytes=live)
    limit = solver._solve_memory_limit_gb(live/GIB)*GIB
    if plan['peak_bytes'] > limit:
        return 'MemoryError: Compressed needs {:.2f} GiB in place of the FMM; {:.2f} GiB allowed.'.format(
            plan['peak_bytes']/GIB, limit/GIB)
    memory_budget.record_plan(plan)
    return None
