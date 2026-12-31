"""Run symmetric flux projections against the same GHOST ends as Round 14."""
from pathlib import Path
import sys,inspect
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_14/R2'))
from cross import run,ds,adapt,long

def span12():
    # Change the span grid only. Keep the original module globals so the
    # exterior generator exposes the same face mask as in the baseline.
    g=run.base
    src=inspect.getsource(g)
    pattern='count=max(2,round(span*n/12))'
    assert src.count(pattern)==1
    local={}
    exec(src.replace(pattern,'count=12'),g.__globals__,local)
    run.base=local['exterior']

def execute(shape):
    assert shape in ('T','F','S')
    if shape=='S':
        span12()
        import windows
        ds.window_check=windows.verify(ds.rings)
        windows.install(run.solve.fixed.compress)
    if shape=='F':
        from freeze import install
        install(ds,sys.argv[1])
    split=adapt('A','T' if shape=='S' else shape)
    ds.split=split
    ds.target=HERE/f'A_{shape}.npz'
    src=inspect.getsource(ds.solve)
    src=src[:src.index('        if h not in {M,cap2}:continue')]+'''
        if h%8==0:log('mode',h)
    audits=np.array(Table.audits)
    del mixed
    for o in ss+[cross]:o.close_streaming()
    log("start projections")
    import flux
    result=flux.solve(t,ed,N,U,split,bands,drives,fixed,root,xyz,log)
    result.update(audit=audits,body_cond=bc,assembly=assembly,projected_error=err_t,
         cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-start,
         peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    if 'window_check' in globals():result['window_check']=window_check
    np.savez_compressed(target,**result)
    log('finished')
    raise SystemExit
'''
    exec(src,vars(ds))
    run.solve.run(6,16,'cross')

if __name__=='__main__':execute(sys.argv[2])
