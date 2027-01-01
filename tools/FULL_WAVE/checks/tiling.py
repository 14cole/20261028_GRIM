"""Try alternative divisions of the exact physical panel.

Every source remains in its original orbit. Do not change any rank test,
near quadrature or mesh choice. All tests use the production native kernel.
"""
from contextlib import contextmanager
import ctypes as ct
from time import perf_counter
from unittest.mock import patch
import numpy as np
from scipy.spatial import cKDTree

from fullwave import axial
from fullwave.assembly import Operator,_Map,active_indices,_parallel,I
from fullwave.direct import support_points,slab_rows
from fullwave.topology import check


METHODS = ('rows','cluster','columns','tiles','joint')
ORIGINAL = axial._reduce_exact
LAYOUT = axial._layout


def column_workers(op,rows,columns,*,threads,cancel):
    """Keep independent writers, now each assigned a disjoint set of columns."""
    if type(op) is not Operator or op.near_tolerance is not None or columns is None:
        raise ValueError("Worker experiment requires homogeneous sampled source columns")
    check(cancel)
    width = len(columns)
    r = _Map(op.map[:,rows])
    active = active_indices(r.a,op.nt)
    if op._panels is None:
        stride = op.native.fw_panels(0,None,None)
        storage = np.empty((op.nt,stride),np.uint8)
        op.native.fw_panels(op.nt,op.t.ctypes.data,storage.ctypes.data)
        op._panels = storage
    stop = I(0)
    data = np.zeros((len(rows),width),complex)

    def block(i,j):
        c = _Map(op.map[:,columns[i:j]])
        cols = active_indices(c.a,op.nt)
        status = op.native.fw_assemble(op.nt,op.t.ctypes.data,len(active),active.ctypes.data,
            len(cols),cols.ctypes.data,ct.byref(r),ct.byref(c),width,data.ctypes.data+i*data.itemsize,
            op.par.ctypes.data,op.rules,None if op.sheet is None else op.sheet.ctypes.data,
            ct.byref(stop),op._panels.ctypes.data,None)
        if status<0:
            raise MemoryError('Column kernel could not allocate temporary panels')
        if status:
            raise InterruptedError('Column kernel canceled')

    if width and len(rows):
        _parallel(width,threads,block,stop,cancel,interruptible=True)
    if not np.isfinite(data).all():
        raise ValueError('Nonfinite column assembly')
    return data


def edges(a,b,ends,height,cap):
    """Use whole axial leaves, so no projected column crosses a tile boundary."""
    first = a
    while first<b:
        budget = cap//height
        if ends[first+1]-ends[first]>budget:
            return
        stop = min(b,np.searchsorted(ends,ends[first]+budget,side='right')-1)
        yield first,int(stop)
        first = stop


def direct(it,targets,cols,a,b,*,method,ends,positions=None,cap=8_388_608):
    """Replace the production exact path on the specified subinterval only."""
    if method=='rows':
        return ORIGINAL(it,targets,cols,a,b)
    if method not in METHODS or len(cols)!=ends[b]-ends[a]:
        raise ValueError('Wrong exact interval or method')
    tic = perf_counter()
    rows = it.rows
    saved = []
    if method in ('cluster','joint'):
        perm = cKDTree(positions[rows],leafsize=8).indices
        rows = rows[perm]
        index = np.argsort(perm)
        for t in targets:
            saved.append((t,t.transforms))
            t.transforms = [(d,index[r],s,h,p) for d,r,s,h,p in t.transforms]
    try:
        for t in targets:
            t.direct(cols,a,b)
        tiles = list(edges(a,b,ends,len(rows),cap)) if method in ('tiles','joint') else []
        it.stats.record('reduction',tic)
        if tiles and tiles[-1][1]==b and len(tiles)>1:
            for lo,hi in tiles:
                take = slice(ends[lo]-ends[a],ends[hi]-ends[a])
                raw = it.integrate(rows,cols[take])
                tic = perf_counter()
                for t in targets:
                    check(it.cfg.cancel)
                    old,projections,selection = t.data,t.projections,t.selection
                    reduced = slice(t.cols[lo]-t.cols[a],t.cols[hi]-t.cols[a])
                    t.data = old[:,reduced]
                    t.projections = [p[take,reduced].tocsr() for p in projections]
                    t.selection = slice(t.cols[lo],t.cols[hi])
                    t.consume(raw,0)
                    t.data,t.projections,t.selection = old,projections,selection
                it.stats.record('reduction',tic)
                del raw
            return
        height = min(slab_rows(len(cols)),max(1,cap//len(cols)))
        for i in range(0,len(rows),height):
            selection = rows[i:i+height]
            if method=='columns':
                tic = perf_counter()
                raw = column_workers(it.op,selection,cols,threads=it.threads,cancel=it.cfg.cancel)
                it.stats.record('assembly',tic)
                it.info['integrated_entries'] += raw.size
            else:
                raw = it.integrate(selection,cols)
            tic = perf_counter()
            for t in targets:
                t.consume(raw,i)
            it.stats.record('reduction',tic)
            del raw
    finally:
        for t,transform in saved:
            t.transforms = transform


@contextmanager
def active(method,cap=8_388_608):
    data = {}

    def layout(op,*args,**kwargs):
        value = LAYOUT(op,*args,**kwargs)
        if value is not None:
            data['ends'] = value[-1]
            if method in ('joint','cluster'):
                data['positions'] = support_points(op)
        return value

    def trial(*args):
        return direct(*args,method=method,cap=cap,**data)

    with patch.object(axial,'_layout',layout),patch.object(axial,'_reduce_exact',trial):
        yield
