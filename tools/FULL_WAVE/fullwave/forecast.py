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



def prepared_bytes(value):
    """Bound arrays kept alive by a prepared surface or hybrid skin, without copying them.

    Follow array bases and count shared data once. Include sparse arrays and
    the solver's own containers. Never inspect user callbacks or their globals.
    """
    import sys
    import numpy as np

    seen = set()
    def visit(obj):
        if id(obj) in seen or obj is None:
            return 0
        seen.add(id(obj))
        n = sys.getsizeof(obj,0)
        if isinstance(obj,np.ndarray):
            if isinstance(obj.base,np.ndarray):
                return n+visit(obj.base)
            return max(n,obj.nbytes)
        if isinstance(obj,dict):
            return n+sum(visit(x) for x in obj.values())
        if isinstance(obj,(tuple,list,set)):
            return n+sum(visit(x) for x in obj)
        if type(obj).__module__.startswith((__package__+'.','scipy.sparse.')) and hasattr(obj,'__dict__'):
            return n+visit(vars(obj))
        return n
    return visit(value)


def retain_next(first,second,progress):
    """Make room for a second mesh during the first solve, or reprepare it later."""
    if second is None:
        return True
    extra = prepared_bytes(second)
    h = first.get('hierarchy')
    fits = first['estimated_bytes']+extra<=first['budget_bytes']
    keys = ('allocate','factor_allocate','solve_allocate')
    if not fits or (h and min(h[key] for key in keys)<=extra):
        first['notes'].append("Rebuild the finer discretization after solving to stay within the memory budget")
        if progress:
            progress("Both grids checked. Releasing the fine mesh to make space for the first solve.")
        return False
    first['next_grid_bytes'] = extra
    first['estimated_bytes'] += extra
    if h:
        h['reserve'] += extra
        h['estimate'] += extra
        for key in keys:
            h[key] -= extra
        if 'ram_retention_limit' in h:
            h['ram_retention_limit'] = min(h['ram_retention_limit'],*(h[key] for key in keys))
    if progress:
        progress(f"With both grids prepared the first solve needs about {first['estimated_bytes']/1e9:.2f} GB.")
    return True


def sweep_bytes(shape, refined):
    """Reserve the result and live direction data separately from each frequency's matrix.

    A verified grid keeps the direct complex difference and signed dB
    change. Folding needs copies of the look frames, permutations and
    output panels. A two-grid comparison additionally holds both field
    slices and the masks, changes and magnitudes from compare_samples().
    Include sorted angular ranges, circular windows and local changes
    even for the single-grid sensitivity check.
    Allow for per-frequency diagnostics even for a very small angular cut.
    """
    az, el, frequencies, channels = shape
    looks = az * el
    stored = looks * frequencies * channels * (36 if refined else 16)
    directions = looks * (1280 if refined else 768)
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
