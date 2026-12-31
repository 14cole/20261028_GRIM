"""Use the existing mixed EFIE and restrict the final system to the parent spaces."""
import sys,inspect
from cross import run,ds,adapt,HERE
import numpy as np

def execute(case,shape):
    assert case=='A' and shape in 'TF'
    if shape=='F':
        from freeze import install
        install(ds,sys.argv[1])
    split=adapt(case,shape)
    ds.split=split
    ds.target=HERE/f'{case}_{shape}.npz'
    src=inspect.getsource(ds.solve)
    src=src[:src.index('        if h not in {M,cap2}:continue')]+'''
        if h%8==0:log('mode',h)
    audits=np.array(Table.audits)
    del mixed
    for o in ss+[cross]:o.close_streaming()
    log("start projections")
    import restrict
    result=restrict.solve(t,ed,N,U,split,bands,drives,fixed,root,xyz,log)
    result.update(audit=audits,body_cond=bc,assembly=assembly,projected_error=err_t,
         cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-start,
         peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    np.savez_compressed(target,**result)
    log('finished')
    raise SystemExit
'''
    exec(src,vars(ds))
    run.solve.run(6,16,'cross')

if __name__=='__main__':execute(*sys.argv[2:])
