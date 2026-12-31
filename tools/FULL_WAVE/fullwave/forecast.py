"""Empirical cost of the surface solve after preflight.

Coefficients refer to four CPU threads and the shipped kernels. They
are planning aids. Neither rank nor sustained CPU speed is known yet.
"""
from __future__ import annotations

from math import log2


def surface_seconds(size,rows,sizes,looks,threads,high,algorithm='dense',precision='auto',media=1):
    """Estimate assembly, factorization and substitution separately."""
    entries = sum(s*s for s in sizes)
    peak = max(sizes)
    reciprocal = algorithm=='symmetric'
    # Physical test rows are shared between sectors. Reciprocal assembly
    # skips much of the lower triangle but includes full witness rows.
    integration = media*rows*((8.6e-7 if high else 1.55e-7)*size+(.001 if high else .00046))
    if reciprocal:
        integration *= .59
    if algorithm in ('hierarchical','axial','symmetric'):
        # Projection, compressed strips, merges and joins. Slow growth
        # in work per entry reflects the larger high-frequency ranks.
        factors = entries*(2.35e-7+3.5e-8*max(0.,log2(max(1,peak)/10000.)))
        if reciprocal:
            factors *= 1.04
        if precision=='double':
            factors *= 1.65
    else:
        factors = 2.5e-8*entries
        for s in sizes:
            single = precision=='mixed' or (precision=='auto' and s>=2048)
            factors += (2.45e-11 if single else 4.3e-11)*s**3
    # Both polarizations at each independent incidence. The estimate
    # does not assume a successful illumination rank reduction.
    reads = 2*looks*(8.e-11*entries+2.35e-7*size)
    return (1.+integration+factors+reads)*4/min(threads,4)
