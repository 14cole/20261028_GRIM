"""Partition a rectangular pair evaluation over currents or physical faces.

The experimental worker shares no destination entry with a peer. If the
halves of a current fall in more than one group of test faces, assign
private rows and add them at a barrier in a fixed order. Maps stay inside
the experiment. Do not pass a shadow map to any other kernel.
"""
import ctypes as ct
from math import ceil

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import reverse_cuthill_mckee
from scipy.spatial import cKDTree

from fullwave.assembly import I, _Map, _parallel
from fullwave.topology import check
from .pick import columns


def bounds(n,threads):
    if n<1:
        return []
    step = ceil(n/max(1,min(64,threads)))
    return [slice(i,min(i+step,n)) for i in range(0,n,step)]


def faces(a,nt):
    return np.unique(a.indices//3%nt,return_inverse=True)


def partition(a,nt,workers,kind,xyz=None):
    """Assign every incident test half to exactly one output row."""
    cells,which = faces(a,nt)
    which = which.ravel()
    shape = len(cells),a.shape[1]
    pieces = bounds(len(cells),workers)
    if not pieces:
        return None,[],np.empty(0,int)
    cols = np.repeat(np.arange(a.shape[1],dtype=np.int32),np.diff(a.indptr))
    order = np.arange(len(cells))
    if kind=='band':
        # Order only the induced graph, with one edge for a shared current.
        graph = csr_matrix((np.ones(len(which)),(which,cols)),shape=shape)
        order = reverse_cuthill_mckee(graph@graph.T,symmetric_mode=True)
    elif kind=='spatial':
        order = cKDTree(xyz[cells],leafsize=4).indices
    elif kind!='natural':
        raise ValueError('Unknown face partition')
    worker = np.empty(len(cells),np.int32)
    groups = []
    for i,part in enumerate(pieces):
        select = order[part]
        worker[select] = i
        groups.append(np.ascontiguousarray(np.sort(cells[select]),np.int32))
    base = len(pieces)
    if shape[1]*base>2**31-1:
        raise ValueError('Too many working rows')
    codes,inverse = np.unique(cols*base+worker[which],return_inverse=True)
    parent = codes//base
    repeats = np.flatnonzero(parent[1:]==parent[:-1])+1
    fold = parent[repeats]
    target = parent.copy()
    target[repeats] = shape[1]+np.arange(len(repeats))
    # Reuse column-major counts for the physical halves. Reindex only
    # the final ordered scatter. Distinct workers now have disjoint rows.
    c = a.tocoo()
    r = _Map(csr_matrix((c.data,(c.row,target[inverse.ravel()])),
                        shape=(a.shape[0],shape[1]+len(fold))))
    return r,groups,fold


class Kernel:
    def __init__(self,op,workers):
        if op.near_tolerance is not None or not 1<=workers<=64:
            raise ValueError('Use the ordinary native quadrature and 1 to 64 workers')
        self.c = op.map.tocsc()
        self.xyz = op.t.mean(1)
        self.op = op
        self.threads = workers
        if op._panels is None:
            stride = op.native.fw_panels(0,None,None)
            storage = np.empty((op.nt,stride),np.uint8)
            op.native.fw_panels(op.nt,op.t.ctypes.data,storage.ctypes.data)
            op._panels = storage
        self.cache = None

    def sources(self,cols,split):
        if self.cache is None or self.cache[0]!=split or not np.array_equal(self.cache[1],cols):
            slices = bounds(len(cols),self.threads if split else 1)
            data = [(sl.start,*columns(self.c,self.op.nt,cols[sl])) for sl in slices]
            count = len(faces(self.c[:,cols],self.op.nt)[0]) if split else len(data[0][2])
            self.cache = split,cols.copy(),data,count
        return self.cache[2:]

    def make(self,rows,cols,kind):
        a,op = self.c,self.op
        sources,nc = self.sources(cols,kind=='source')
        nr = len(faces(a[:,rows],op.nt)[0])
        fold = []
        if kind in ('row','source'):
            tests = [(sl.start,*columns(a,op.nt,rows[sl]))
                     for sl in bounds(len(rows),self.threads if kind=='row' else 1)]
        else:
            r,groups,fold = partition(a[:,rows],op.nt,self.threads,kind,self.xyz)
            tests = [(0,r,faces) for faces in groups]
        work = [(i,j,r,rr,c,cc) for i,r,rr in tests for j,c,cc in sources if len(rr) and len(cc)]
        pairs = [len(rr)*len(cc) for _,_,_,rr,_,cc in work]
        info = dict(rows=len(rows),columns=len(cols),cells=nr,sources=nc,
                    calls=len(work),pairs=sum(pairs),unique=nr*nc,max_pairs=max(pairs,default=0),
                    extra_bytes=len(fold)*len(cols)*16)
        return work,fold,info

    def matrix(self,rows,cols,kind,cancel=None,*,serial=False):
        check(cancel)
        if not len(rows) or not len(cols):
            raise ValueError('Empty rectangle')
        work,fold,info = self.make(rows,cols,kind)
        width = len(cols)
        result = np.zeros((len(rows)+len(fold),width),complex)
        op = self.op
        stop = I(0)
        def launch(lo,hi):
            for i,j,r,rr,c,cc in work[lo:hi]:
                origin = result.ctypes.data+(i*width+j)*result.itemsize
                status = op.native.fw_assemble(op.nt,op.t.ctypes.data,len(rr),rr.ctypes.data,
                    len(cc),cc.ctypes.data,ct.byref(r),ct.byref(c),width,origin,
                    op.par.ctypes.data,op.rules,None if op.sheet is None else op.sheet.ctypes.data,
                    ct.byref(stop),op._panels.ctypes.data,None)
                if status<0:
                    raise MemoryError('Assembly failed')
                if status>0:
                    raise InterruptedError('Assembly canceled')
        if serial:
            launch(0,len(work))
        else:
            _parallel(len(work),self.threads,launch,stop,cancel,interruptible=True)
        check(cancel)
        for i,j in enumerate(fold):
            if i%32==0:
                check(cancel)
            result[j] += result[len(rows)+i]
        return result[:len(rows)],info
