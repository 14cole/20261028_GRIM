"""Preserve a physical sector before recompression and factorization.

Save only numeric arrays, with no pickle. Include the independent row
projection, transmit vectors, receive rows and operator metadata. Replays
can measure an unprojected residual against the full assembled tree too.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
from time import perf_counter, process_time

import numpy as np
from scipy.sparse import csr_matrix

from fullwave.assembly import waves
from fullwave.axial import assemble_stream
from fullwave.direct import Stats
from fullwave.files import frame
from fullwave.hierarchy import Hierarchy, Settings, Budget, Piece
from fullwave.symmetry import fold_looks

from .axial_cost import setup
from .metrics import report


def nodes(tree,tag='z'):
    yield tag,tree
    if tree.children:
        for i,child in enumerate(tree.children):
            yield from nodes(child,tag+str(i))


def pack(h,metadata,send,receive):
    data = dict(**metadata,send=send,receive=receive,order=h.order,
                cuts=[0]+[q.hi for q in h.root.leaves()],
                sketch=h.sketch,probe_values=h.test.data,probe_rows=h.test.indptr,
                probe_index=h.test.indices,tolerance=h.cfg.tolerance,leaf=h.cfg.leaf,
                symmetric=h.cfg.symmetric,regional=h.cfg.regional)
    if h.weight is not None:
        data['weight'] = h.weight
    for tag,x in nodes(h.root):
        if x.children is None:
            data[tag] = x.diag
        else:
            for side,parts in zip(('a','b'),(x.upper,x.lower)):
                data[tag+side] = len(parts)
                for i,p in enumerate(parts):
                    key = f'{tag}{side}{i}'
                    if p.q is not None:
                        data[key+'q'] = p.q
                    data[key+'v'] = p.v
    return data


def load(path,limit=9_000_000_000):
    with np.load(path,allow_pickle=False) as f:
        files = set(f.files)
        order = f['order']
        cfg = Settings(np.dtype('complex64'),float(f['tolerance']),int(f['leaf']),96,Budget(limit),None,
                       symmetric=bool(f['symmetric']),regional=bool(f['regional']))
        h = Hierarchy(order,cfg,cuts=f['cuts'])
        if 'weight' in files:
            h.weight = f['weight']
        h.sketch = f['sketch']
        h.test = csr_matrix((f['probe_values'],f['probe_index'],f['probe_rows']),shape=h.sketch.shape)
        for tag,x in nodes(h.root):
            if x.children is None:
                x.diag = cfg.store(f[tag],diagonal=True)
                assert x.diag.shape==(x.n,x.n)
                continue
            for side,parts in zip(('a','b'),(x.upper,x.lower)):
                for i in range(int(f[tag+side])):
                    key = f'{tag}{side}{i}'
                    q = cfg.store(f[key+'q']) if key+'q' in files else None
                    parts.append(Piece(q,cfg.store(f[key+'v'])))
                if parts:
                    assert sum(p.n for p in parts)==(x.mid-x.lo if side=='a' else x.hi-x.mid)
        info = {key:f[key].item() for key in ('ghz','sector','unknowns','kind','threads_input')}
        return h,f['send'],f['receive'],info


def apply(h,x):
    """Apply every stored physical piece in complex double, in internal order."""
    x = np.asarray(x,complex)
    y = np.zeros_like(x)
    for _,node in nodes(h.root):
        if node.children is None:
            a = slice(node.lo,node.hi)
            y[a] += node.diag.astype(complex)@x[a]
            continue
        for first,col,parts in ((node.lo,slice(node.mid,node.hi),node.upper),
                                (node.mid,slice(node.lo,node.mid),node.lower)):
            for piece in parts:
                row = slice(first,first+piece.n)
                first += piece.n
                v = piece.v.astype(complex)
                q = piece.q.astype(complex) if piece.q is not None else None
                u = v@x[col]
                y[row] += u if q is None else q@u
                if h.cfg.symmetric:
                    y[col] += v.T@(x[row] if q is None else q.T@x[row])
    return y


def audit(h,rhs,x):
    b = rhs[h.order]
    if h.weight is not None:
        b *= h.weight[:,None]
    denom = np.linalg.norm(b,axis=0)
    if np.any(denom==0):
        raise ValueError('A sector excitation vanished')
    z = apply(h,x[h.order])
    delta = z-b
    full = np.linalg.norm(delta,axis=0)/denom
    sketch = np.linalg.norm(h.test@z-h.sketch@x[h.order],axis=0)/denom
    return dict(full_residual=float(full.max()),worst_column=int(full.argmax()),
                independent_defect=float(sketch.max()))


def incident(p,sector,count,threads):
    """Pick an evenly spaced subset of the live sector/polarization columns."""
    az = np.arange(360.)
    g = p.blocks[sector]
    r,pol,_ = fold_looks(p.symmetry,p.k,*frame(az,np.zeros_like(az)))
    bs,ws = [],[]
    for first in range(0,len(r),16):
        s = slice(first,first+16)
        b,w = waves(p.mesh,p.electric,p.k,r[s],pol[s],share=p.operator.share,
                    magnetic=p.magnetic,threads=threads)
        send = np.column_stack([lift.T@b for lift in g.lifts])/g.multiplicity[:,None]
        receive = np.column_stack([lift.T@w for lift in g.lifts])
        live = abs(send).max(0)>2.e-13*abs(b).max()
        bs.append(send[:,live])
        ws.append(receive[:,live])
    count = min(count,sum(v.shape[1] for v in bs))
    if count<1:
        raise ValueError('All waves in sector vanished')
    select = np.linspace(0,sum(v.shape[1] for v in bs)-1,count).round().astype(int)
    return np.column_stack(bs)[:,select],np.column_stack(ws)[:,select]


def build(path,ghz,kind,leaf,sector,count,threads):
    beg,cpu = perf_counter(),process_time()
    p = setup(ghz,kind,'survey',leaf,1.e-5,threads,None)
    opt = p.diagnostics['hierarchy']
    if sector is None:
        sector = int(np.argmax([len(q.rows) for q in p.blocks]))
    stats = Stats(progress=lambda msg: print(msg,file=sys.stderr,flush=True))
    matrices = assemble_stream(p.operator,p.blocks,threads,None,stats,opt)
    h = matrices[sector]
    inputs = dict(ghz=ghz,sector=sector,unknowns=p.operator.size,kind=kind,threads_input=threads)
    del matrices
    send,receive = incident(p,sector,count,threads)
    assembled,elapsed = perf_counter()-beg,process_time()-cpu
    data = pack(h,inputs,send,receive)
    path.parent.mkdir(exist_ok=True,parents=True)
    np.savez(path,**data)
    del data,p
    # Restore and independently compare the product with the witness
    # rows computed by integrating the original physical operator.
    hh,b,w,meta = load(path)
    assert inputs==meta
    np.testing.assert_array_equal(b,send)
    np.testing.assert_array_equal(w,receive)
    rng = np.random.default_rng(5174)
    x = rng.normal(size=(len(h),12))+1j*rng.normal(size=(len(h),12))
    z = apply(h,x)
    restored = apply(hh,x)
    roundtrip = np.linalg.norm(z-restored)/np.linalg.norm(z)
    independent = np.linalg.norm(hh.test@restored-hh.sketch@x,axis=0)/np.linalg.norm(restored,axis=0)
    report('tree_save',beg,**inputs,path=str(path),leaf=leaf,n=len(h),columns=send.shape[1],
           direct_s=assembled,direct_cpu_s=elapsed,tree_bytes=hh.cfg.budget.bytes,
           stages=stats.seconds,axial=stats.axial,roundtrip=float(roundtrip),
           independent_defect=float(independent.max()))


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('path',type=Path)
    p.add_argument('--ghz',type=float,default=4.)
    p.add_argument('--kind',choices=['pec','loaded','layer'],default='loaded')
    p.add_argument('--leaf',type=int,default=1280)
    p.add_argument('--sector',type=int)
    p.add_argument('--count',type=int,default=128)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--historical',action='store_true',help='Use pre-portability mesh ordering')
    Path('scratch').mkdir(exist_ok=True)
    from .mesh_trace import order
    args = vars(p.parse_args())
    with order(not args.pop('historical')):
        build(**args)
