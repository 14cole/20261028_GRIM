"""Only prepare row starts at triangles which the native loop will actually visit.

Keep source maps as valid CSR. The test map below is a private ctypes
object coupled with its exact active indices. It is never passed to SciPy.
"""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import ctypes as ct
from time import perf_counter,process_time

import numpy as np

from fullwave.assembly import _Map
from .metrics import report
from . import pick


class Window(_Map):
    def __init__(self,starts,indices,values):
        if (not starts.flags.c_contiguous or not indices.flags.c_contiguous or
                not values.flags.c_contiguous or starts.dtype!=np.int32 or
                indices.dtype!=np.int32 or values.dtype!=np.float64):
            raise ValueError('Native index windows need contiguous int32 and float64')
        self.storage = starts,indices,values
        ct.Structure.__init__(self,starts.ctypes.data,indices.ctypes.data,values.ctypes.data)


class Lookup:
    """Sparse test map for a single source matrix with fixed geometry."""
    def __init__(self,a,nt,kind):
        self.c = a.tocsc()
        self.nt = nt
        self.kind = kind
        if self.c.indptr.dtype!=np.int32 or self.c.indices.dtype!=np.int32 or a.dtype!=float:
            raise ValueError('Expected a real int32-indexed current map')
        valence = np.diff(self.c.indptr)
        n = int(valence.max(initial=0))
        self.width = n if 0<n<=6 and np.all(valence==n) else None
        self.count = a.shape[0]
        if self.count not in (3*nt,6*nt):
            raise ValueError('Invalid mesh size')
        self.offset = np.arange(4,dtype=np.int32)
        self.last = None

    def window(self,index):
        c,nt = self.c,self.nt
        if self.width is not None and self.kind!='slice':
            w = self.width
            ii = c.indices.reshape(-1,w)[index].ravel()
            v = c.data.reshape(-1,w)[index].ravel()
            order = np.argsort(ii,kind='stable')
            column = (order//w).astype(np.int32)
        else:
            a = c[:,index]
            ii,v = a.indices,a.data
            order = np.argsort(ii,kind='stable')
            column = np.repeat(np.arange(len(index),dtype=np.int32),np.diff(a.indptr))[order]
        ids = ii[order]
        if len(ids)>np.iinfo(np.int32).max:
            raise ValueError('Too many half edges for int32')
        # fw_assemble indexes r only at i=active[ii], rows 3i..3i+3,
        # and the same four starts displaced by 3*nt for M. Shared
        # endpoints of adjacent windows get identical values.
        faces = np.ascontiguousarray(np.unique((ids//3)%nt),dtype=np.int32)
        starts = np.zeros(self.count+1,dtype=np.int32)
        offsets = 3*faces[:,None]+self.offset
        starts[offsets] = ids.searchsorted(offsets)
        if self.count==6*nt:
            offsets += 3*nt
            starts[offsets] = ids.searchsorted(offsets)
        return Window(starts,column,v[order]),faces

    def __call__(self,side,index):
        if side=='test':
            return self.window(index)
        state = self.last
        if state is None or not np.array_equal(state[0],index):
            self.last = state = index.copy(),pick.columns(self.c,self.nt,index)
        return state[1]


def validate(expected,actual,nt):
    (a,x),(b,y) = expected,actual
    if not isinstance(b,Window):
        return pick.validate(expected,actual)
    np.testing.assert_array_equal(x,y)
    if not a.a.has_sorted_indices:
        a.a.sort_indices()
    starts,cols,values = b.storage
    for shift in range(0,a.a.shape[0],3*nt):
        rows = shift+3*x[:,None]+np.arange(4)
        np.testing.assert_array_equal(a.a.indptr[rows],starts[rows])
    np.testing.assert_array_equal(a.a.indices,cols)
    np.testing.assert_array_equal(a.a.data,values)
    return len(x),len(cols)


def build(op,kind):
    return pick.select(op,kind) if kind in pick.METHODS else Lookup(op.map,op.nt,kind)


def timing(op,selections,method,workers,rounds):
    start,cpu = perf_counter(),process_time()
    lookup = build(op,method)
    setup = perf_counter()-start
    plans = []
    for side,idx in selections:
        if side=='source':
            plans.append((idx,[]))
        else:
            plans[-1][1].append(idx)
    start = perf_counter()
    for _ in range(rounds):
        for src,panels in plans:
            lookup('source',src)
            if workers==1:
                for part in panels:
                    lookup('test',part)
            else:
                with ThreadPoolExecutor(workers) as pool:
                    tasks = [pool.submit(lookup,'test',part) for part in panels]
                    for result in tasks:
                        result.result()
                    del result,tasks
    return setup,perf_counter()-start,process_time()-cpu


def main(kind,ghz,leaf,width,workers,cycles,rounds):
    op,plans,meta = pick.rectangle(ghz,kind,leaf,width,workers)
    rng = np.random.default_rng(714)
    for cycle in range(cycles):
        for mode in rng.permutation(['current','colkeep','slice','fixed']).tolist():
            for active in (1,workers):
                begin = perf_counter()
                setup,wall,cpu = timing(op,plans,mode,active,rounds)
                lookup = build(op,mode)
                counts = [validate(pick.original(op.map,op.nt,idx),lookup(side,idx),op.nt)
                          for side,idx in plans]
                del lookup
                report('row_windows',begin,kind=kind,ghz=ghz,leaf=leaf,width=width,workers=workers,
                       mode=mode,cycle=cycle,active=active,rounds=rounds,case_info=meta,
                       maps=len(plans),entries=sum(n for _,n in counts),error=0.,
                       setup_s=setup,wall_s=wall,cpu_s=cpu)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=('pec','loaded'))
    p.add_argument('ghz',type=float)
    p.add_argument('--leaf',type=int,default=2048)
    p.add_argument('--width',type=int,default=0)
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--cycles',type=int,default=3)
    p.add_argument('--rounds',type=int,default=3)
    main(**vars(p.parse_args()))
