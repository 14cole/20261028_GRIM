"""Can a child factor apply just the independent columns of a distant coupling?

Instrument individual symmetric joins on a frozen tree. All reported solves
retain the same outer current check, followed by a double-precision all-row
check. The experimental setup is in memory and has no paging support.
"""
from __future__ import annotations

from argparse import ArgumentParser
from copy import copy
from functools import wraps
from pathlib import Path
from time import perf_counter,process_time
from unittest.mock import patch


from fullwave import hierarchy,lowrank,blocked
from . import tree_replay


def build_trial(tolerance,mode,minimum,batch,details):
    ordinary = hierarchy.SymmetricJoin
    assert ordinary is lowrank.SymmetricJoin

    class Branch:
        def __init__(self,node,left,near=True,depth=0):
            self.node = node
            self.n,self.bytes = node.n,node.bytes
            self.largest_rank,self.pivot = node.largest_rank,node.pivot
            self.left = left
            self.near = near
            self.depth = depth

        def solve(self,b,cancel,*,overwrite=False):
            node = self.node
            if mode=='full':
                return node.solve(b,cancel,overwrite=overwrite)
            n,k = b.shape
            work = node.bytes/(n*b.dtype.itemsize)
            bound = min(k*.48,k*work/(work+3*k))
            limit = int(bound*.9)
            accept = (not self.near and n>=minimum and limit>=48 and
                      (mode!='left' or self.left) and (mode!='right' or not self.left))
            if accept:
                run = dict(rows=n,cols=k,side='Q' if self.left else 'VT',
                           depth=self.depth,limit=limit,node_factor_bytes=node.bytes)
                details.append(run)
                start,cpu = perf_counter(),process_time()
                data = b if mode=='tall' else b.T
                trial = lowrank.approximate(data,tolerance,limit,cancel,batch=batch)
                run.update(reduce_s=perf_counter()-start,reduce_cpu=process_time()-cpu)
                if trial is not None:
                    q,v,residual = trial
                    u,w = (q,v) if mode=='tall' else (v.T,q.T)
                    then,work0 = perf_counter(),process_time()
                    x = node.solve(u,cancel)
                    after,work1 = perf_counter(),process_time()
                    y = blocked.product(x,w,cancel)
                    if overwrite:
                        b[:] = y
                        y = b
                    run.update(rank=len(w),local=residual,solve_s=after-then,
                               solve_cpu=work1-work0,lift_s=perf_counter()-after,
                               lift_cpu=process_time()-work1)
                    return y
            if isinstance(node,ordinary):
                # Correct for this join at full rank. Only compress the original
                # incident fields in the more distant of its two subproblems.
                child = copy(node)
                child.left = Branch(node.left,self.left,not self.left,self.depth+1)
                child.right = Branch(node.right,self.left,self.left,self.depth+1)
                return child.solve(b,cancel,overwrite=overwrite)
            return node.solve(b,cancel,overwrite=overwrite)

    def coupling(left,right,corner,cancel):
        # A stored upper corner is Q V. Q drives the left solve, V^T
        # drives the right one. Unwrap both before incident field solves.
        z = ordinary(Branch(left,True),Branch(right,False),corner,cancel)
        z.left,z.right = left,right
        return z

    return coupling


def run(path,label,mode,tolerance,minimum,batch,reference):
    work = []
    method = build_trial(tolerance,mode,minimum,batch,work)
    original = tree_replay.report
    @wraps(original)
    def report(case,start,**extra):
        details = dict(mode=mode,tolerance=tolerance,minimum=minimum,batch=batch,blocks=work)
        # The ephemeral currents are used only by the independent audit,
        # not as a second input to future trials.
        return original(case,start,response=details,**extra)
    with patch.object(hierarchy,'SymmetricJoin',method),patch.object(tree_replay,'report',report):
        tree_replay.run(path,'ldl',label,reference,False,800,3.,96)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('path',type=Path)
    p.add_argument('label')
    p.add_argument('mode',choices=['full','wide','tall','left','right'])
    p.add_argument('--reference',default='current')
    p.add_argument('--tolerance',type=float,default=2.e-6)
    p.add_argument('--minimum',type=int,default=900)
    p.add_argument('--batch',type=int,default=64)
    run(**vars(p.parse_args()))
