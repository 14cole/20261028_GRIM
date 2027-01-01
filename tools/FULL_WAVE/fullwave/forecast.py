"""Empirical cost of the surface solve after preflight.

Coefficients refer to four CPU threads and the shipped kernels. They
are planning aids. Neither rank nor sustained CPU speed is known yet.
"""
from __future__ import annotations

from math import log2


def effective_size(sizes):
    """Dense factor work divided by matrix area, with units of currents."""
    return sum(int(n)**3 for n in sizes)/sum(int(n)**2 for n in sizes)


def axial_size(sizes,leaf):
    return max(sizes)>2*leaf and effective_size(sizes)>=6000


def prefer_axial(sizes,spans,axes,swap,leaf):
    """Measured PEC crossover for long bodies with a common axial ordering."""
    if not axial_size(sizes,leaf):
        return False
    # Reversing the long axis or exchanging it with another one would
    # split a row orbit between two strips.
    longest,second,_ = sorted(range(3),key=lambda i:spans[i],reverse=True)
    return (longest not in axes and longest not in swap and
            bool(spans[longest]>=4.*spans[second]))


def pec_scale(algorithm,sizes):
    """Correction to shared-host calibration for long, in-core PEC sweeps.

    See checks.estimate_report for the measurements, fit and holdouts.
    Bound extrapolation and leave the cost of extra checks unchanged.
    """
    if algorithm not in ('axial','dense'):
        return 1.
    shape = effective_size(sizes)/6000.
    a,b = (.61,-.37) if algorithm=='axial' else (.79,-.18)
    return min(1.,max(.45,a*shape**b))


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


def sweep_bytes(shape, refined):
    """Reserve the result and live direction data separately from each frequency's matrix.

    A verified grid keeps the direct complex difference and signed dB
    change. Folding needs copies of the look frames, permutations and
    output panels. A two-grid comparison additionally holds both field
    slices and the masks, changes and magnitudes from compare_samples().
    Allow for per-frequency diagnostics even for a very small angular cut.
    """
    az, el, frequencies, channels = shape
    looks = az * el
    stored = looks * frequencies * channels * (36 if refined else 16)
    directions = looks * (896 if refined else 512)
    records = frequencies * (65536 if refined else 32768)
    return stored + directions + records


def plan_summary(records):
    """Summarize solve(..., plan=True). Each grid releases its factors before the next."""
    from math import fsum
    if not records:
        raise ValueError("Expected at least one frequency plan")
    peak = max(records, key=lambda d:d['estimated_bytes'])
    return dict(frequencies=len({d['ghz'] for d in records}), grids=len(records),
                estimated_seconds=fsum(d['estimated_seconds'] for d in records),
                mesh_seconds=fsum(d.get('mesh_seconds',0.) for d in records),
                estimated_bytes=peak['estimated_bytes'], peak_ghz=peak['ghz'],
                sweep_bytes=max(d.get('sweep_bytes',0) for d in records),
                estimated_disk_bytes=max(d.get('estimated_disk_bytes',0) for d in records),
                over_budget=any(d['estimated_bytes']>d.get('budget_bytes',float('inf')) for d in records),
                alerts=sum(len(d.get('alerts',())) for d in records))
