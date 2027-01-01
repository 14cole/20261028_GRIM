"""Measure disk retention on the frozen physical sector, then run complete sweeps."""
from argparse import ArgumentParser
from contextlib import nullcontext
from pathlib import Path
import sys
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np
from fullwave.direct import Stats
from fullwave.disk import Files,Spool
from fullwave.hierarchy import Budget
from . import measure,sector_trial,tree_data,warm
from .metrics import report,score,peak_mib


def freeze(path,tmp,limit,packed):
    h,b,w,meta = tree_data.load(path)
    h.cfg.budget = Budget(limit)
    h.cfg.spool = Spool(tmp,3_000_000_000)
    h.cfg.pack_scratch = packed
    for _,node in tree_data.nodes(h.root):
        if node.diag is not None:
            node.diag = h.cfg.store(node.diag,diagonal=True)
        for p in (*node.upper,*node.lower):
            p.q,p.v = h.cfg.store(p.q),h.cfg.store(p.v)
    assert not h.cfg.budget.bytes
    return h,b,w,meta


def replay(path,mode,width,budget,cache,tolerance,packed):
    start = perf_counter()
    tmp = Files(Path('scratch'))
    log = []
    try:
        h,b,w,meta = freeze(path,tmp,int(budget*1.e9),packed)
        cfg = h.cfg
        cfg.factor_tolerance = tolerance
        guard = cfg.budget
        tag = dict(path=str(path),width=width,mode=mode,limit_GB=budget,cache_GB=cache,
                   tolerance=tolerance,packed=packed,**meta,n=len(h),columns=b.shape[1])
        stats = Stats()
        upload = cfg.spool.written
        tic,cpu = perf_counter(),process_time()
        guard.enter('factorization',guard.limit)
        f = h.factor(stats,None)
        pause = perf_counter()
        before = cfg.spool.loaded
        guard.enter('substitution',guard.limit)
        active = warm.active(log,int(cache*1.e9),mode=='stack') if mode!='cold' else nullcontext()
        x = np.empty_like(b)
        with active:
            for i in range(0,b.shape[1],width):
                sl = slice(i,i+width)
                x[:,sl] = h.solve(b[:,sl],stats,None,f)
        done,ticks = perf_counter(),process_time()-cpu
        info = dict(factor_s=pause-tic,solve_s=done-pause,wall_s=done-tic,ticks=ticks,
                    upload=upload,reads=cfg.spool.loaded-before,peak_solve_MiB=peak_mib(),
                    defect=f.log,memory=log,peak_by_phase=guard.high_water,
                    projected=stats.residual,factor_bytes=f.bytes)
        guard.finish_factor(f)
        assert guard.bytes==0
        disk = cfg.spool.report()
        assert disk['live_bytes']==0
        del f,h
    finally:
        tmp.close()
    h,old,v,_ = tree_data.load(path)
    np.testing.assert_array_equal(b,old)
    np.testing.assert_array_equal(w,v)
    residual = tree_data.audit(h,b,x)
    value = np.sum(x*w,axis=0)
    with np.load(path.with_name(path.stem+'-current-fields.npz'),allow_pickle=False) as base:
        actual = base['z']
        current = base['x']
        change = np.linalg.norm(x-current,axis=0)/np.linalg.norm(current,axis=0)
    report('substitution',start,**tag,**info,disk=disk,**residual,**score(value,actual),
           current_change=float(change.max()),values=value.view(float).tolist(),
           control=actual.view(float).tolist())


def main():
    p = ArgumentParser()
    p.add_argument('mode',choices=('cold','keep','stack'))
    p.add_argument('--cache',type=float,default=3.)
    p.add_argument('--sector',type=Path)
    p.add_argument('--budget',type=float,default=2.)
    p.add_argument('--width',type=int,default=32)
    p.add_argument('--plain',action='store_true')
    p.add_argument('--threshold',type=float,default=.03)
    a,rest = p.parse_known_args()
    if (not 1<=a.width<=128 or not 0<=a.cache<=32 or not .05<a.budget<=32 or
            not 2.e-4<=a.threshold<=.03):
        p.error('Choose valid batch, memory and tolerance settings')
    if a.sector is not None:
        if rest:
            p.error('Unexpected remaining arguments')
        return replay(a.sector,a.mode,a.width,a.budget,a.cache,a.threshold,not a.plain)
    capture = []
    emit = measure.report
    def log(*args,**kwargs):
        emit(*args,**kwargs,memory=capture,cache_GB=a.cache,retention=a.mode)
    sys.argv[1:] = rest
    with patch.object(measure,'report',log):
        if a.mode=='cold':
            return sector_trial.main()
        with warm.active(capture,int(a.cache*1.e9),a.mode=='stack'):
            return sector_trial.main()


if __name__=='__main__':
    main()
