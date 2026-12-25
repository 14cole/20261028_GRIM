"""Where GHOST meets the FMM: which systems get it, its operator, and what happens if it fails.

``GHOST_2D_FMM=0`` turns it off. Compressed then uses its hierarchical matrix, as it does for
every system that the FMM does not cover.
"""
from functools import partial
import time
import warnings

import numpy as np

from ghost_backend.compressed import hmatrix, runtime
from ghost_backend.execution.memory import release_free_heap
from ghost_backend.execution.options import environment_value
from ghost_backend.fmm import libraries
from ghost_backend.fmm.errors import Unsupported
from ghost_backend.fmm.expansions import Expansions
from ghost_backend.fmm.forecast import Allowance, forecast, near_bytes
from ghost_backend.fmm.integrity import COARSE, Stamps, compare, recheck
from ghost_backend.fmm.media import media_of
from ghost_backend.fmm.nearfield import Quadrature
from ghost_backend.fmm.operator import FMMOperator
from ghost_backend.fmm.tree import Pool, tree_of
from ghost_backend.twod.operators import get_assembly_threads


def unavailable():
    """Why this process does not use the FMM at all, or None. The first call loads the libraries."""
    setting = environment_value('GHOST_2D_FMM', '').strip() or '1'
    if setting not in ('0', '1'):
        raise ValueError('GHOST_2D_FMM must be 0 or 1.')
    if setting == '0':
        return 'GHOST_2D_FMM=0'
    try:
        libraries.load()
    except Unsupported as error:
        return str(error)
    return None


def planned(model, coordinates, radius, waves):
    """The FMM's storage forecast in place of the hierarchical ``model``, which it keeps for a change of operator."""
    if unavailable():
        return model
    waves = sorted({complex(k) for k in waves}, key=abs)
    kept = {k: v for k, v in model.items() if k.startswith(('medium', 'attenuation', 'rank_model'))}
    return dict(kept, compressed=model, **forecast(coordinates, radius, waves))


def build(oracle, coordinates):
    """(FMM operator, None) or (None, why Compressed's own operator has to take the system).

    The reason is empty if the FMM was never meant to have it.
    """
    if unavailable():
        return None, None
    try:
        media_of(oracle)
    except Unsupported:
        return None, None
    try:
        operator = _assemble(oracle, coordinates)
        operator.replacement = partial(_replacement, oracle, coordinates)
        return operator, None
    except (Unsupported, np.linalg.LinAlgError, MemoryError) as error:
        return None, '{}: {}'.format(type(error).__name__, error)


def _replacement(oracle, coordinates, reason):
    """Compressed's own operator for a system whose FMM operator passed, but not its inverse or a solution."""
    own, refused = runtime.take_over(oracle, coordinates, reason)
    return own if own is not None else runtime.build(oracle, coordinates, tile_reason=refused)


def report(reason):
    """Tell the user that the FMM failed, and return what it held to the system."""
    warnings.warn('GHOST switched from the FMM to its hierarchical matrix. Runtime and memory may increase. '+reason,
                  RuntimeWarning, stacklevel=3)
    release_free_heap()


def _assemble(oracle, coordinates):
    started, allowance = time.perf_counter(), Allowance()
    release_free_heap()                 # what the other polarization's solve no longer uses
    radius, pool, stamps = hmatrix.support_radius(oracle.mesh, coordinates), Pool(get_assembly_threads()), Stamps()
    tree, _ = tree_of(coordinates, radius)
    near = near_bytes(tree)
    allowance(near, near)
    elements = Quadrature(oracle, tree)
    media, = elements.media
    with pool.team():
        rows = elements.near_rows(pool, stamps.add)
        runtime.checkpoint()
        expansions = Expansions(tree, [m.k for m in media], quadrature=elements)
        leaves = expansions.leaves(pool, stamps.add)
    seconds = time.perf_counter()-started
    operator = FMMOperator(oracle, coordinates, media, [(a, m, v[0]) for a, m, v in rows], expansions, leaves, 0, pool,
                           stamps=stamps, slack=1. if elements.width == 2 else COARSE)
    operator.near_seconds = seconds
    del rows, leaves, expansions, stamps
    allowance(operator.bytes)
    with pool.team():
        recheck([operator], Quadrature(oracle, tree, second=True), pool)
    compare([operator], oracle)
    operator.evidence.update(
        operator='fmm', unknowns=operator.n, levels=len(operator.levels), media=len(media), stored_bytes=int(operator.bytes),
        **{name+'_bytes': int(size) for name, size in operator.storage().items()}, expansion_orders=operator.ranks(),
        near_error=operator.near_error, comparison=dict(operator.comparison),
        near_seconds=operator.near_seconds, far_seconds=operator.far_seconds, near_check_seconds=operator.near_check_seconds)
    libraries.trim()
    return operator
