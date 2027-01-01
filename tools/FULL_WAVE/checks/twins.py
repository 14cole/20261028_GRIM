"""Exploit matched electric and magnetic flux bases on a complete impedance skin.

Only abutting or overlapping supports can see the local impedance term.
Keep the independent integrated rows there. For every other complete pair,
fold the magnetic tests into a signed permutation of electric-source terms.
No change to currents, residual checking or the system being factored.
"""
from contextlib import contextmanager
import ctypes as ct
from time import perf_counter
from unittest.mock import patch

import numpy as np
from scipy.spatial import cKDTree

from fullwave import axial
from fullwave.assembly import Operator
from fullwave.direct import slab_rows,support_points
from fullwave.topology import check

from . import orbit


class Pairs:
    """Check the identity of the discrete spaces once per physical operator."""
    def __init__(self,op):
        if (type(op) is not Operator or not op.both or op.share or op.size%2 or
                op.near_tolerance is not None or not np.array_equal(op.par[3:5],op.par[5:7])):
            raise ValueError('Require paired currents and equal normalized electric and magnetic kernels')
        self.n = n = op.size//2
        a = op.map
        k = 3*op.nt
        if (a.shape!=(2*k,2*n) or not np.all(np.diff(a.indptr)==1) or
                a.indices[:k].max()>=n or not np.array_equal(a.indices[k:]-n,a.indices[:k]) or
                not np.array_equal(a.data[k:],a.data[:k])):
            raise ValueError('Incomplete or unmatched electric and magnetic maps')
        self.edge = a.indices[:k].reshape(-1,3)

    def select(self,rows,cols):
        """Keep every shared-triangle interaction. Drop only M with a direct J copy."""
        n = self.n
        if (min(rows.min(),cols.min())<0 or max(rows.max(),cols.max())>=2*n or
                len(np.unique(rows))<len(rows) or len(np.unique(cols))<len(cols)):
            raise ValueError('Expected unique physical rows and columns')
        present = np.zeros(n,bool)
        present[cols%n] = True
        # All three edges of a selected face have local terms.
        active = self.edge[present[self.edge].any(axis=1)]
        present[active.ravel()] = True
        duplicate = np.zeros(n,bool)
        duplicate[rows[rows<n]] = True
        drop = (rows>=n)&duplicate[rows%n]&~present[rows%n]
        keep = np.flatnonzero(~drop)
        paired = np.full(n,-1,int)
        twin = np.flatnonzero(drop)
        paired[rows[twin]-n] = twin
        other = paired[rows[keep]%n]
        other[rows[keep]>=n] = -1
        assert np.count_nonzero(other>=0)==len(twin)

        # A cut can bisect a pair. Include the missing columns in the
        # integration, but give them zero coefficient in the original lift.
        idx = np.full(2*n,-1,np.int32)
        idx[cols] = np.arange(len(cols),dtype=np.int32)
        mates = np.where(cols<n,cols+n,cols-n)
        missing = mates[idx[mates]<0]
        idx[missing] = len(cols)+np.arange(len(missing),dtype=np.int32)
        new_cols = np.r_[cols,missing] if len(missing) else cols
        switch = idx[mates] | ((cols>=n).astype(np.int32)<<31)
        return keep,other,new_cols,switch,len(active)


def project(views,keep,other,switch):
    """Use the original summation order. In the second lift, flip every M source."""
    hit = np.flatnonzero(other>=0)
    result,refs = [],[]
    for view,(dest,start,packed,sampled,gain,data,snap) in zip(views,views.arrays,strict=True):
        if sampled is not None or snap is not None:
            raise ValueError('Paired projection requires separate integrated residual rows')
        def append(d,g,p):
            refs.append((d,start,p,None,g,data,None))
            result.append(orbit._Orbit(view.columns,view.stride,*map(orbit.address,refs[-1])))
        append(dest[keep],gain[keep],packed)
        if len(hit):
            d = np.full(len(keep),-1,np.int32)
            g = np.zeros(len(keep))
            d[hit] = dest[other[hit]]
            g[hit] = gain[other[hit]]
            if (d>=0).any():
                z = np.bitwise_xor(switch[packed&np.iinfo(np.int32).max],packed&np.iinfo(np.int32).min)
                assert z.dtype==np.int32
                append(d,g,z)
    array = (orbit._Orbit*len(result))(*result)
    array.arrays = refs
    return array


def direct(it,targets,cols,a,b,lib,pairs,points=None,*,tile=0,minimum=0.):
    """Integrate a physical panel once, directly writing all current projections."""
    tick = perf_counter()
    height,width = len(it.rows),len(cols)
    if not it.cfg.symmetric:
        raise ValueError('Expected reciprocal operator')
    check(it.cfg.cancel)
    keep,other,src,switch,adjacent = pairs.select(it.rows,cols)
    saved = 1.-len(keep)*len(src)/(height*width)
    if saved<minimum:
        it.stats.record('reduction',tick)
        orbit.direct(it,targets,cols,a,b,lib,tile)
        return dict(kept=height,total=height,width=width,extended=width,adjacent=adjacent)
    if points is not None:
        perm = cKDTree(points[it.rows[keep]],leafsize=8).indices
        keep,other = keep[perm],other[perm]
    for t in targets:
        t.direct(cols,a,b)
    views,test = orbit.prepare(targets,height,width)
    assert not test
    work = project(views,keep,other,switch)
    rows = it.rows[keep]
    it.stats.record('reduction',tick)
    # Incomplete source pairs may increase the stride, never the slab budget.
    block = slab_rows(len(src))
    parts = max(1,(width+tile-1)//tile) if tile else 1
    for lo in range(0,len(keep),block):
        check(it.cfg.cancel)
        x = it.integrate(rows[lo:lo+block],src)
        tic = perf_counter()
        orbit.evaluate(lib,work,len(rows),len(src),x,lo,parts,it.threads,it.cfg.cancel)
        it.stats.record('reduction',tic)
        del x
    return dict(kept=len(keep),total=height,width=width,extended=len(src),adjacent=adjacent)


@contextmanager
def active(lib,cluster=False,tile=0,minimum=.2):
    """Optional injection on the full direct entry points during a timing trial."""
    records = []
    data = {}
    def trial(it,targets,cols,a,b):
        if data.get('op') is not it.op:
            data.update(op=it.op,pairs=Pairs(it.op),points=support_points(it.op) if cluster else None)
        records.append(direct(it,targets,cols,a,b,lib,data['pairs'],data['points'],tile=tile,minimum=minimum))
    with patch.object(axial,'_reduce_exact',trial):
        yield records
