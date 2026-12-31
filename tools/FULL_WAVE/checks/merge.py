"""Recompression pilot with known shared subspaces and a tight RAM budget."""
from argparse import ArgumentParser
from time import perf_counter,process_time
import tempfile

import numpy as np
from scipy.linalg import qr
from fullwave.disk import Files,Spool
from fullwave.hierarchy import Budget,Settings,Piece,combine
from .metrics import report


def run(leaf,parts,rank,shared,width,mb,label):
    tic = perf_counter()
    rng = np.random.default_rng(438)
    def random(m,n):
        return (rng.normal(size=(m,n))+1j*rng.normal(size=(m,n))).astype('c8')
    def basis(m,n):
        return qr(random(m,n),mode='economic')[0]
    # The physical source subspace is common to the strips. Use disjoint
    # orthonormal test blocks, different coefficients in each.
    right = basis(width,shared).T
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        files = Files(folder)
        try:
            budget = Budget(int(mb*1e6))
            cfg = Settings(np.complex64,1.e-5,leaf,96,budget,None,Spool(files,10**10))
            # The solver releases consumed extents after merging. Save
            # the seed state so scoring can regenerate each original strip.
            state = rng.bit_generator.state
            for _ in range(parts):
                q = basis(leaf,rank)
                v = random(rank,shared)@right
                rows.append(Piece(cfg.store(q),cfg.store(v)))
            args = dict(leaf=leaf,parts=parts,rank=rank,shared=shared,width=width,
                        cap_MB=mb,bytes_stored=cfg.spool.end,label=label)
            start = perf_counter()
            cpu = process_time()
            try:
                out = combine(rows,cfg)
                if out is None:
                    raise ValueError('Returned a dense block')
            except ValueError as e:
                report('refused',tic,**args,reason=str(e),managed_peak=budget.peak)
                return
            args.update(cpu_seconds=process_time()-cpu,merge_seconds=perf_counter()-start,final_rank=len(out.v),
                        managed_peak=budget.peak,retained=budget.bytes,merges=budget.compressed)
            norm = error = 0.
            rng.bit_generator.state = state
            for i in range(parts):
                x = basis(leaf,rank).astype(complex)@(random(rank,shared)@right)
                y = out.q[i*leaf:(i+1)*leaf].astype(complex)@out.v
                norm += np.linalg.norm(x)**2
                error += np.linalg.norm(x-y)**2
            report('merge',tic,**args,relative_error=float(np.sqrt(error/norm)))
        finally:
            files.close()


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--leaf',type=int,default=256)
    p.add_argument('--parts',type=int,default=16)
    p.add_argument('--rank',type=int,default=96)
    p.add_argument('--shared',type=int,default=135)
    p.add_argument('--width',type=int,default=4096)
    p.add_argument('--mb',type=float,default=450.)
    p.add_argument('--label',default='before')
    run(**vars(p.parse_args()))
