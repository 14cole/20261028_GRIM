"""Make the common 12-cell operator and save its four sectors in scratch."""
from pathlib import Path
import sys,inspect
import numpy as np
from scipy.sparse import save_npz
HERE=Path(__file__).resolve().parent
R15=HERE.parents[1]/'PO_REVIEW_15'
sys.path.insert(0,str(R15/'R1'))
import trial
from trial import run,ds,long

def export(work,ed,N,U,split,bands,drives,fixed,root,xyz,log):
    assert len(bands)==4 and N==19752
    for j in range(4):
        save_npz(work/f'U{j}.npz',U[j])
        np.save(work/f'Z{j}.npy',bands[j])
    return dict(ed=ed,N=N,mask=split.mask,points=split.points,sides=split.sides,ratio=split.ratio,
                drives=np.array(drives),fixed=fixed,root=root,root_xyz=xyz)
def build(work,case):
    if case=='original':
        trial.span12()
        drawing='A'
    else:
        assert case in ('A','B')
        sys.path.insert(0,str(HERE.parent/'R4'))
        import candidate
        g=run.base
        source=inspect.getsource(g)
        candidate.half_taper(long,case)
        candidate.widen_disk(long)
        for before,after in [('abs(rings[:,0]-.016)+rings[:,1]','abs(rings[:,0]-.020)+rings[:,1]'),
                             ('count=max(2,round(span*n/12))','count=12')]:
            assert source.count(before)==1
            source=source.replace(before,after)
        local={}
        exec(source,g.__globals__,local)
        run.base=local['exterior']
        drawing=case
    import windows
    ds.window_check=windows.verify(ds.rings)
    windows.install(run.solve.fixed.compress)
    ds.split=trial.adapt(drawing,'T')
    ds.export=export
    ds.scratch16=work
    src=inspect.getsource(ds.solve)
    src=src[:src.index('        if h not in {M,cap2}:continue')]+'''
        if h%8==0:log('mode',h)
    audits=np.array(Table.audits)
    del mixed
    for o in ss+[cross]:o.close_streaming()
    log("export")
    result=export(scratch16,ed,N,U,split,bands,drives,fixed,root,xyz,log)
    result.update(audit=audits,body_cond=bc,assembly=assembly,projected_error=err_t,
         cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-start,
         peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
         window_check=window_check)
    np.savez_compressed(scratch16/'operator.npz',**result)
    log('finished')
    raise SystemExit
'''
    exec(src,vars(ds))
    run.solve.run(6,16,'cross')
if __name__=='__main__':build(Path(sys.argv[1]),sys.argv[2])
