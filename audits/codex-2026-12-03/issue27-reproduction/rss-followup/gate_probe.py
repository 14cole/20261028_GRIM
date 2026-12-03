"""Exercise physical-process RSS at the TE-to-TM spool transition with synthetic dense tiles."""
import argparse, gc, json, tempfile, time, weakref
from pathlib import Path

import numpy as np
from ghost_backend.execution import memory_budget
from ghost_backend.execution.memory import release_free_heap
from ghost_backend.execution.options import execution_scope, memory_allocation_scope
from ghost_backend.compressed.polarization_cache import build_pair
from ghost_backend.twod.solver import _process_rss_bytes
from ghost_backend.execution.dense_memory import admit_spool, forecast, factor_workspace

MIB=2**20
class Channel:
    process_tiles=False;dropped_routes=0
    def __init__(self,n):
        self.n=n;self.calls=0;self.entries=0
    def get_with_error(self,rows,cols):
        self.calls+=1;self.entries+=len(rows)*len(cols)
        vals=np.sin((rows[:,None]+1)*(cols[None,:]+1)*.091)
        return vals.astype(complex),np.zeros_like(vals)
class Pair:
    process_tiles=False
    def __init__(self,n):
        self.oracles=(Channel(n),Channel(n));self.n=n
    def get_with_error(self,rows,cols):
        return [o.get_with_error(rows,cols) for o in self.oracles]

def reload(args):
    n=4096; xy=np.column_stack((np.arange(n,dtype=float),np.zeros(n)))
    result={}
    with tempfile.TemporaryDirectory() as directory:
        with memory_allocation_scope(args.cap/1024), memory_budget.scope() as ledger, execution_scope(dict(factorization='compressed',blas_threads=1,assembly_threads=1,compressed_storage_mib=args.cap)):
            memory_budget.record_plan(dict(model='gate_probe',process_geometry_bytes=128*MIB,process_baseline_bytes=128*MIB))
            result['baseline_rss']=ledger.baseline_rss
            te, tm=build_pair(Pair(n),xy,tile=64,budget=args.cap*MIB,spool_directory=directory)
            result.update(te=te.bytes,tm_spool=tm.spool_bytes,tm_metadata=tm.resident_bytes,tiles=len(te.tiles),after_build_rss=_process_rss_bytes())
            owner=weakref.ref(te);del te
            gc.collect()
            result['te_released']=owner() is None
            result['released_rss']=_process_rss_bytes()
            if args.trim: release_free_heap()
            result['at_gate_rss']=_process_rss_bytes()
            try:
                tm.load()
            except MemoryError as exc:
                result.update(outcome='refused',message=str(exc))
            else:
                # load verifies every serialized tile hash itself
                result.update(outcome='loaded',loaded=tm.loaded_bytes,retained=tm.resident_bytes)
            result['last_gate']=ledger.events[-1]
    return result
def dense(args):
    matrix=np.ones((768,768),dtype='complex128',order='F')
    n=len(matrix)
    with memory_allocation_scope(args.cap/1024),memory_budget.scope() as ledger,execution_scope(dict(factorization='dense',dense_residual_storage='disk',assembly_threads=1,blas_threads=1)):
        plan=forecast(n,180,180,0,32*n*n,0,True)
        assert plan['residual_storage']=='disk',plan
        memory_budget.record_plan(plan)
        region=[np.ones((81,81),complex) for _ in range(2048)]
        anchors=region[::64]
        del region
        gc.collect()
        before=_process_rss_bytes()
        if args.trim:release_free_heap()
        after=_process_rss_bytes()
        try:admit_spool(matrix)
        except MemoryError as ex: outcome=str(ex)
        else: outcome='admitted'
        return dict(after_gc=before,at_gate=after,cap=args.cap*MIB,actual_matrix=matrix.nbytes,live_anchors=sum(a.nbytes for a in anchors),outcome=outcome,final_batch=plan['angle_batch_size'],workspace=factor_workspace(n))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('case',choices=['dense','reload'])
    p.add_argument('cap',type=int)
    p.add_argument('dest',type=Path)
    p.add_argument('--trim',action='store_true')
    args=p.parse_args()
    s=time.monotonic()
    res=(reload if args.case=='reload' else dense)(args)
    res.update(trim=args.trim,cap_mib=args.cap,elapsed=time.monotonic()-s)
    args.dest.write_text(json.dumps(res,indent=2)+'\n')
    print(json.dumps(res),flush=True)
