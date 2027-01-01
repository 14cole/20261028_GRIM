"""Fold physical rows directly into signed symmetry sectors.

Retain precise samples before conversion to the working precision.
When electric and magnetic bases match on a complete loaded skin,
the nonlocal submatrix [T K, K -T] also admits a signed row copy.
"""
import ctypes as ct
from time import perf_counter

import numpy as np

from .assembly import Operator, _parallel
from .direct import slab_rows
from .native import library, I, P
from .topology import check


class _Orbit(ct.Structure):
    _fields_ = [('columns',I),('stride',I),('dest',P),('start',P),('packed',P),
                ('probe',P),('gain',P),('out',P),('witness',P)]


def address(a):
    return None if a is None else a.ctypes.data


def prepare(targets,height,width):
    """Build signed input lists once per physical rectangle."""
    refs,views,witness = [],[],[]
    for t in targets:
        data = t.data
        if (data.dtype!=np.complex64 or data.ndim!=2 or data.strides[1]!=data.itemsize or
                data.strides[0]%data.itemsize or not data.flags.writeable):
            raise ValueError("Expected writable contiguous complex64 rows")
        rows,cols = data.shape
        stride = data.strides[0]//data.itemsize
        if stride<cols or max(stride,height,width,rows)>2**31-1:
            raise ValueError('Orbit matrix too large')
        seen = np.zeros(rows,bool)
        for (d,x,g,probe,_),p in zip(t.transforms,t.projections,strict=True):
            if not len(d):
                continue
            for idx,bound in ((d,rows),(x,height)):
                if (idx.shape!=d.shape or idx.dtype.kind not in 'iu' or idx.min()<0 or idx.max()>=bound or
                        len(np.unique(idx))!=len(idx)):
                    raise ValueError('Orbit map must be injective')
            if (g.shape!=d.shape or not np.isfinite(g).all() or np.iscomplexobj(g) or seen[d].any() or
                    p.shape!=(width,cols) or p.format!='csr' or p.nnz>width or np.any(np.diff(p.indptr)>1)
                    or np.iscomplexobj(p.data) or not np.all(abs(p.data)==1) or
                    p.indices.min(initial=0)<0 or p.indices.max(initial=0)>=cols):
                raise ValueError('Invalid signed orbit')
            seen[d] = True
            c = p.tocsc()
            start = np.ascontiguousarray(c.indptr,dtype=np.int32)
            packed = np.asarray(c.indices,dtype=np.int32) | ((c.data<0).astype(np.int32)<<31)
            dest = np.full(height,-1,np.int32)
            dest[x] = d
            gain = np.zeros(height)
            gain[x] = g
            sampled = snap = None
            if not t.cfg.symmetric:
                hit = np.flatnonzero(probe>=0)
                if len(hit):
                    sampled = np.full(height,-1,np.int32)
                    sampled[x[hit]] = np.arange(len(hit))
                    snap = np.empty((len(hit),cols),complex)
                    witness.append((t,d[hit],snap))
            refs.append((dest,start,packed,sampled,gain,data,snap))
            views.append(_Orbit(cols,stride,*map(address,refs[-1])))
        if not seen.all():
            raise ValueError('Missing projected destination row')
    array = (_Orbit*len(views))(*views)
    # Retain the arrays behind every pointer, including slices and snapshots.
    array.arrays = refs
    return array,witness


def evaluate(views,height,width,z,offset,parts,threads,cancel):
    """Each physical row can be written independently."""
    if (z.dtype!=complex or z.ndim!=2 or not z.flags.c_contiguous or z.shape[1]!=width or
            offset<0 or offset+len(z)>height or not 0<parts<=width):
        raise ValueError('Misaligned orbit input')
    lib = library()
    stop = I(0)
    def call(i,j):
        status = lib.fw_orbits(i,j,offset,width,z.ctypes.data,len(views),ct.byref(views),parts,ct.byref(stop))
        if status:
            raise InterruptedError('Orbit projection canceled')
    _parallel(len(z),threads,call,stop,cancel,interruptible=True)


def flush(witness,cancel):
    for target,active,exact in witness:
        check(cancel)
        target.h.sketch[:,target.selection] += target.sketch[:,active]@exact


class Pairs:
    """Check the identity of the discrete spaces once per physical operator."""
    def __init__(self,op):
        if (type(op) is not Operator or not op.both or op.share or not op.size or op.size%2 or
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
        if np.count_nonzero(other>=0)!=len(twin):
            raise ValueError('Missing current partner')

        # A cut can bisect a pair. Include the missing columns in the
        # integration, but give them zero coefficient in the original lift.
        idx = np.full(2*n,-1,np.int32)
        idx[cols] = np.arange(len(cols),dtype=np.int32)
        mates = np.where(cols<n,cols+n,cols-n)
        missing = mates[idx[mates]<0]
        if len(cols)+len(missing)>2**31-1:
            raise ValueError('Paired columns exceed the native index range')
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
            result.append(_Orbit(view.columns,view.stride,*map(address,refs[-1])))
        append(dest[keep],gain[keep],packed)
        if len(hit):
            d = np.full(len(keep),-1,np.int32)
            g = np.zeros(len(keep))
            d[hit] = dest[other[hit]]
            g[hit] = gain[other[hit]]
            if (d>=0).any():
                z = np.bitwise_xor(switch[packed&np.iinfo(np.int32).max],packed&np.iinfo(np.int32).min)
                if z.dtype!=np.int32:
                    raise ValueError('Signed current indices must fit in int32')
                append(d,g,z)
    array = (_Orbit*len(result))(*result)
    array.arrays = refs
    return array


def pairs(op):
    """Test the map once. Partial skins, variable bases and regions use all rows."""
    try:
        return Pairs(op)
    except ValueError:
        return None


def reduce(it,targets,cols,a,b,*,tile):
    tick = perf_counter()
    height,width = len(it.rows),len(cols)
    check(it.cfg.cancel)
    for t in targets:
        t.direct(cols,a,b)
    views,tests = prepare(targets,height,width)
    rows = it.rows
    src = cols
    info = it.info
    info['direct_panels'] = info.get('direct_panels',0)+1
    if it.cfg.symmetric and it.pairs is not None:
        keep,other,extended,switch,_ = it.pairs.select(rows,cols)
        cost = len(keep)*len(extended)
        if cost<=.8*height*width:
            views = project(views,keep,other,switch)
            rows,src = rows[keep],extended
            info['paired_panels'] = info.get('paired_panels',0)+1
            info['entries_saved'] = info.get('entries_saved',0)+height*width-cost
    it.stats.record('reduction',tick)
    block = slab_rows(len(src))
    parts = max(1,(width+tile-1)//tile) if tile else 1
    for lo in range(0,len(rows),block):
        check(it.cfg.cancel)
        x = it.integrate(rows[lo:lo+block],src)
        tick = perf_counter()
        evaluate(views,len(rows),len(src),x,lo,parts,it.threads,it.cfg.cancel)
        it.stats.record('reduction',tick)
        del x
    tick = perf_counter()
    flush(tests,it.cfg.cancel)
    it.stats.record('reduction',tick)
