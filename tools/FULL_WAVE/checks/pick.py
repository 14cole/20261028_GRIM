"""Time the sparse-map work around the integration kernel for one rectangle."""
from argparse import ArgumentParser
from math import ceil
from time import perf_counter,process_time

import numpy as np

from fullwave.assembly import _Map,active_indices
from fullwave.axial import _layout
from fullwave.direct import slab_rows
from .axial_cost import setup
from .mesh_trace import order
from .metrics import report


def original(a,nt,index):
    z = _Map(a[:,index])
    return z,active_indices(z.a,nt)


def columns(a,nt,index):
    # For a small slice, identify active faces from the selected half
    # functions and avoid taking a dense difference over all row starts.
    part = a[:,index]
    return _Map(part),np.unique((part.indices//3)%nt).astype(np.int32,copy=False)


def select(op,mode):
    matrix,method = (op.map.tocsc(),columns) if 'col' in mode else (op.map,original)
    cache = None
    def lookup(side,index):
        nonlocal cache
        if side=='test' or 'keep' not in mode:
            return method(matrix,op.nt,index)
        if cache is None or not np.array_equal(cache[0],index):
            cache = index.copy(),method(matrix,op.nt,index)
        return cache[1]
    return lookup


def validate(expected,actual):
    (a,x),(b,y) = expected,actual
    assert np.array_equal(x,y)
    assert a.a.shape==b.a.shape
    if not a.a.has_sorted_indices:
        a.a.sort_indices()
    if not b.a.has_sorted_indices:
        b.a.sort_indices()
    for name in ('indptr','indices','data'):
        assert np.array_equal(getattr(a.a,name),getattr(b.a,name))
    return len(x),len(a.a.data)


def rectangle(ghz,kind,leaf,width,workers):
    with order(False):
        plan = setup(ghz,kind,'survey',leaf,1.e-5,workers,None)
    h,op = plan.diagnostics['hierarchy'],plan.operator
    count = 1<<h['depth']
    raw,cuts,_,_,sources,ends = _layout(op,plan.blocks,count,h['symmetric'])
    a = count//2
    b = a+(width or a)
    if not 0<a<b<=count:
        raise ValueError('Invalid number of source leaves')
    rows = raw[cuts[a-1]:cuts[a]]
    cols = sources[ends[a]:ends[b]]
    slab = slab_rows(len(cols))
    picks = []
    for lo in range(0,len(rows),slab):
        picks.append(('source',cols))
        slab_rows_i = rows[lo:lo+slab]
        n = ceil(len(slab_rows_i)/workers)
        picks += [('test',slab_rows_i[i:i+n]) for i in range(0,len(slab_rows_i),n)]
    return op,picks,dict(dof=int(op.size),panels=op.nt,strips=count,rows=len(rows),
                         columns=len(cols),slab=slab,slabs=ceil(len(rows)/slab))


def timing(op,picks,mode):
    start,cpu = perf_counter(),process_time()
    lookup = select(op,mode)
    setup = perf_counter()-start
    tic = perf_counter()
    column = row = 0.
    for side,idx in picks:
        then = perf_counter()
        q,tri = lookup(side,idx)
        del q,tri
        if side=='source':
            column += perf_counter()-then
        else:
            row += perf_counter()-then
    elapsed,ticks = perf_counter()-tic,process_time()-cpu
    return dict(build_s=setup,column_s=column,row_s=row,wall_s=elapsed,worker_s=ticks)


METHODS = ('current','keep','col','colkeep')


def main(ghz,kind,leaf,width,workers,cycles):
    start = perf_counter()
    op,picks,case = rectangle(ghz,kind,leaf,width,workers)
    args = dict(ghz=ghz,kind=kind,leaf=leaf,width=width,workers=workers,cycles=cycles)
    case.update(setup_s=perf_counter()-start)
    rng = np.random.default_rng(2843)
    for cycle in range(cycles):
        for mode in rng.permutation(METHODS).tolist():
            begin = perf_counter()
            stats = timing(op,picks,mode)
            lookup = select(op,mode)
            sizes = [validate(original(op.map,op.nt,idx),lookup(side,idx)) for side,idx in picks]
            del lookup
            report('selection',begin,method=mode,args=args,rectangle=case,cycle=cycle,
                   maps=len(picks),faces=sum(n for n,_ in sizes),entries=sum(n for _,n in sizes),
                   maximum_error=0.,**stats)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=('pec','loaded'))
    p.add_argument('ghz',type=float)
    p.add_argument('--leaf',type=int,default=2048)
    p.add_argument('--width',type=int,default=0)
    p.add_argument('--workers',type=int,default=4,help='Number of worker maps to construct per slab')
    p.add_argument('--cycles',type=int,default=4)
    main(**vars(p.parse_args()))
