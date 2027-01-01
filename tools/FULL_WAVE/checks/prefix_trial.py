"""Test contiguity and precomputed rank decisions for out-of-core preconditioning.

Replay an actual operator with the original full block products. Compare factor
and staging costs separately. Include an independent full-precision residual
against the unmodified, reloaded operator in every trial.
"""
from argparse import ArgumentParser
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import correction
from fullwave.disk import Spool
from fullwave.hierarchy import Budget,Piece

from . import tree_data,warm_trial


def stage(cfg,q,v,variant,tolerance,log):
    hint = None
    if q is not None:
        log['strips'] += 1
        log['qbytes'] += q.nbytes
        log['vbytes'] += v.nbytes
        if variant in ('rows','both'):
            log['moved'] += int(not v.flags.c_contiguous)*v.nbytes
            log['moved'] += int(not q.flags.f_contiguous)*q.nbytes
            q,v = np.asfortranarray(q),np.ascontiguousarray(v)
        if variant in ('hint','both'):
            hint = (tolerance,correction.row_cut(v,tolerance,cfg.cancel))
    return Piece(cfg.store(q),cfg.store(v),hint)


def run(path,variant,threshold,plain,budget):
    details = dict(variant=variant,strips=0,moved=0,qbytes=0,vbytes=0)
    emit = warm_trial.report

    def freeze(path,tmp,limit,packed):
        h,b,w,meta = tree_data.load(path)
        h.cfg.budget = Budget(limit)
        h.cfg.spool = Spool(tmp,3_000_000_000)
        h.cfg.pack_scratch = packed
        start,cpu = perf_counter(),process_time()
        for _,node in tree_data.nodes(h.root):
            if node.diag is not None:
                node.diag = h.cfg.store(node.diag,diagonal=True)
            for parts in (node.upper,node.lower):
                for i,p in enumerate(parts):
                    parts[i] = stage(h.cfg,p.q,p.v,variant,threshold,details)
        details.update(stage_s=perf_counter()-start,stage_cpu=process_time()-cpu)
        assert not h.cfg.budget.bytes
        return h,b,w,meta

    def report(key,start,**data):
        details['factor_reads'] = data['disk']['read_bytes']-data['reads']
        details['work_s'] = data['wall_s']+details['stage_s']
        details['work_cpu'] = data['ticks']+details['stage_cpu']
        emit('prefix',start,**details,**data)

    with ExitStack() as patches:
        if variant=='before':
            patches.enter_context(patch.object(correction,'prefix_available',new=lambda a,axis:False))
        patches.enter_context(patch.object(warm_trial,'freeze',freeze))
        patches.enter_context(patch.object(warm_trial,'report',report))
        warm_trial.replay(path,'cold',128,budget,0.,threshold,not plain)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('variant',choices=('before','prefix','rows','hint','both'))
    p.add_argument('--threshold',type=float,default=.03)
    p.add_argument('--budget',type=float,default=2.)
    p.add_argument('--plain',action='store_true')
    p.add_argument('--path',type=Path,default=Path('scratch/tree4.npz'))
    args = p.parse_args()
    if not .0002<=args.threshold<=.03 or not .05<args.budget<=8.:
        p.error('Check the memory budget and approximate factor tolerance')
    run(**vars(args))
