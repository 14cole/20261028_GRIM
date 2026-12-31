"""Storage profiles of an actual upper sibling of the coated airframe.

Keep separate pilots for final and incremental joins, using the same
directly integrated row strips. Compare every entry with its uncompressed
double-precision value. No angular scattering accuracy is inferred.
"""
from argparse import ArgumentParser
import tempfile
from time import perf_counter,process_time

import numpy as np
from fullwave.axial import Target, _layout
from fullwave.direct import Stats,slab_rows
from fullwave.disk import Files,Spool
from fullwave.hierarchy import Settings,Budget,Hierarchy,combine,reduce_piece,Piece
from .axial_cost import setup
from .metrics import report


def run(ghz,leaf,sector,mode,threads,kind):
    t0,cpu = perf_counter(),process_time()
    tol = 1.e-5
    p = setup(ghz,kind,'survey',leaf,tol,threads,None)
    config = p.diagnostics['hierarchy']
    n = 1<<config['depth']
    if n<8:
        raise ValueError("Choose at least eight leaves")
    raw,cuts,parts,x,sources,ends = _layout(p.operator,p.blocks,n,config['symmetric'])
    half = n//2
    part = parts[sector]
    cols = sources[ends[half]:]
    stats = Stats()
    settings = Settings(np.complex128,tol,leaf,96,Budget(6_000_000_000),None,
                        symmetric=config['symmetric'])
    part.matrix = Hierarchy(part.order,settings,cuts=part.cuts)
    if settings.symmetric:
        part.matrix.weight = p.blocks[sector].multiplicity[part.order].astype(float)
    saving = dict(ghz=ghz,kind=kind,native_threads=threads,dof=p.operator.size,
                  sector=sector,mode=mode,strips=n,leaf=leaf,
                  support=[int(part.cuts[half]),int(part.cuts[-1]-part.cuts[half])])
    with tempfile.TemporaryDirectory() as folder:
        files = Files(folder)
        try:
            cfg = Settings(np.complex64,tol,leaf,96,Budget(6_000_000_000),None,
                           Spool(files,6_000_000_000))
            pieces = []
            ranges = []
            reference = files.new()
            compressed = 0
            norms = []
            top = err = 0.
            piece_time = join_time = join_cpu = 0.
            ranks = []
            # Keep the exact controls in their own file to avoid counting
            # the reference matrix as compressed working memory.
            for i in range(half):
                lo,hi = cuts[i:i+2]
                t = Target(part,i,n,cuts,np.empty(0,int),stats,threads)
                t.direct(cols,half,n)
                height = slab_rows(len(cols))
                for pos in range(lo,hi,height):
                    tile = p.operator.submatrix(raw[pos:min(pos+height,hi)],cols,threads=threads)
                    t.consume(tile,pos-lo)
                    del tile
                norms.append(float(np.linalg.norm(t.data)))
                t.data.tofile(reference)
                start = perf_counter()
                out = reduce_piece(t.data.astype('c8'),cfg)
                piece_time += perf_counter()-start
                del t.data,t
                pieces.append(out)
                compressed += out.bytes
                ranks.append(len(out.v))
                if mode=='quarter' and (i+1)%(half//4)==0:
                    size = half//4
                    if size<2:
                        continue
                    sub = pieces[-size:]
                    start,prev = perf_counter(),process_time()
                    result = combine(sub,cfg,depth=1)
                    join_time += perf_counter()-start
                    join_cpu += process_time()-prev
                    if result is not None:
                        cfg.budget.add(-result.bytes)
                        new = Piece(cfg.store(result.q),cfg.store(result.v))
                        pieces[-size:] = [new]
                        ranges.append(len(new.v))
                        del result
            initial = cfg.spool.live
            if mode!='individual':
                start,prev = perf_counter(),process_time()
                merged = combine(pieces,cfg)
                join_time += perf_counter()-start
                join_cpu += process_time()-prev
                if merged is not None:
                    cfg.budget.add(-merged.bytes)
                    pieces = [Piece(cfg.store(merged.q),cfg.store(merged.v))]
                    del merged
            stop = perf_counter()
            saving.update(total_before_check_s=stop-t0,cpu_before_check_s=process_time()-cpu,piece_s=piece_time,
                          join_s=join_time,join_cpu=join_cpu,strip_ranks=ranks,strip_bytes=compressed,
                          first_merge_rank=ranges,before_final_bytes=initial,ranks=[len(v.v) for v in pieces],
                          final_bytes=cfg.spool.live,peak_bytes=cfg.spool.end,managed_work=cfg.budget.peak)
            reference.seek(0)
            width = saving['support'][1]
            for piece in pieces:
                q = None if piece.q is None else piece.q.read()
                v = piece.v.read()
                for offset in range(0,piece.n,128):
                    section = slice(offset,min(piece.n,offset+128))
                    ref = np.fromfile(reference,dtype=complex,
                                      count=(section.stop-offset)*width).reshape(-1,width)
                    test = v[section] if q is None else q[section]@v
                    err += float(np.linalg.norm(ref-test))**2
                    top += float(np.linalg.norm(ref))**2
                piece.discard()
            assert cfg.spool.live==0 and not reference.read(1)
            assert np.isclose(top,np.sum(np.square(norms)))
            report('physical_join',t0,**saving,relative=(err/top)**.5)
        finally:
            files.close()


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--ghz',type=float,default=3.)
    p.add_argument('--leaf',type=int,default=1280)
    p.add_argument('--sector',type=int,default=2)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--kind',choices=('pec','loaded'),default='loaded')
    p.add_argument('mode',choices=('individual','quarter','whole'))
    run(**vars(p.parse_args()))
