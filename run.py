"""One isolated, pinned solver per arm. All hooks are process local."""
import sys,time,json,resource,os
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'study'))
import compare,extension
from compare import trial,candidates,large,np
from ghost_backend.compressed import hmatrix as h,hmatrix_factor as hf
def measure():
    now=Path('/proc/self/status').read_text().split('VmRSS:')[1].split()[0]
    return [int(now),resource.getrusage(resource.RUSAGE_SELF).ru_maxrss]
marks=[]
def trace(obj,key):
    prior=getattr(obj,key)
    def call(*a,**kw):
        start=time.perf_counter()
        marks.append([key,0,*measure()])
        result=prior(*a,**kw)
        marks.append([key,round(time.perf_counter()-start,6),*measure()])
        return result
    setattr(obj,key,call)
def run(case,mode,tag,seed=0,threads=1):
    d=root/'work'/case
    d.mkdir(exist_ok=True,parents=True)
    dst=d/(tag+'.json')
    assert not dst.exists()
    if case in ('cards','shield15','skew3750','magnetic'):
        trial.specimen=large.shape
    elif case.startswith('fresh'):
        from transfer import heldout
        trial.specimen=heldout
    elif case.startswith('small'):
        import controls
        trial.specimen=lambda key:controls.control(key[5:])
    elif case in ('fan','fansmall','shell'):
        trial.specimen=extension.make
        if case!='fansmall':
            opts=trial.automatic_options
            trial.automatic_options=lambda _:opts(5.5)
            scope=trial.execution_scope
            def auto(o,**kw):
                o['factorization']='automatic'
                return scope(o,**kw)
            trial.execution_scope=auto
    elif case in ('loss','ecc','stack','weak','core','extreme'):
        from fixtures import variant
        trial.specimen=variant
    elif case.startswith('cyl'):
        import circle
        trial.specimen=circle.concentric
    if case=="skew3750":
        opt=trial.automatic_options
        trial.automatic_options=lambda _:opt(3.5)
        sc=trial.execution_scope
        def multi(o,**kw):
            o["factorization"]="automatic"
            return sc(o,**kw)
        trial.execution_scope=multi
    if mode=='cached':
        import cached
        cached.install()
    elif mode in ('scoped','scopedoff','standard'):
        import scoped
        scoped.install(legacy=mode=='scopedoff')
    elif mode=='integrated':
        import combined
        combined.install()
    elif mode in ('together','compact','release','early','halves','blocked','slim','late','light','bounded','packed'):
        candidates.install('together')
        import radial
        radial.install()
        if mode!='together':
            import memory
            memory.install(mode)
    elif mode not in ('base','weighted','dense'):
        import layers
        if mode in ('guard','quarter'):
            layers.install('rows')
            layers.guard()
            if mode=='quarter':
                old=h.fit_tolerance
                h.fit_tolerance=lambda oracle: min(old(oracle),2.5e-13) if layers.nested(type('T',(),{'oracle':oracle})) else old(oracle)
        else:layers.install(mode)
    if os.getenv('PROFILE'):
        for fn in ('_sweep_qr','_qr_basis','solve'):trace(trial.sweep,fn)
        for fn in ('relative_errors','reconstruction_errors'):trace(hf.HMatrixFactor,fn)
        trace(h.HMatrixOperator,'__matmul__')
    trace(h,'_assemble')
    for name in ('_build','_condition','solve'):trace(hf.HMatrixFactor,name)
    if os.getenv('SPLIT') and mode!='dense':
        solve=trial.sweep.solve
        count=[]
        def capture(factor,rhs,*a,**kw):
            x=solve(factor,rhs,*a,**kw)
            with (d/f'{tag}-r{len(count)}.npy').open('xb') as f:
                np.save(f,rhs-factor.a.matmul(x),allow_pickle=False)
            count.append(1)
            return x
        trial.sweep.solve=capture
    trial.entry(case,'weighted' if mode in ('scoped','cached') else mode if mode in ('dense','weighted') else 'stock',seed,d,tag,threads)
    r=json.loads(dst.read_bytes())
    r.update(arm=mode,events=candidates.events,marks=marks)
    dst.write_text(json.dumps(r,allow_nan=False)+'\n')
if __name__=='__main__':run(*sys.argv[1:4],*[int(x) for x in sys.argv[4:]])
