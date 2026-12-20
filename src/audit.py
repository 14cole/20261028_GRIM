"""Run compressed then fresh dense with the same mesh. Score all original RHS columns."""
from pathlib import Path
import os,sys,json,hashlib
import numpy as np
import model
import spectrum as sp
from ghost_backend.twod.assembly import kernels as K
from unittest.mock import patch
def grid(name,folder='raw'):
    rec=json.load(open(folder+'/'+name+'-points.json'))
    inc=[];obs=list(range(360))
    for pt in rec['roots']:
        inc.extend([pt['inc'],pt['obs']])
        delta=np.r_[0.,np.geomspace(1e-14,1e-3,44),[.999e-4,1.001e-4,.99e-4,1.01e-4]]/pt['speed']
        obs.extend(pt['obs']+np.r_[delta,-delta])
        obs.append(pt['inc'])
    return np.unique(inc),np.unique(obs)

def project_store():
    results=[];calls=[]
    def hook(*args,**kw):
        v=Kdirect(*args,**kw)
        f=sp.spectral(*args,**kw)
        calls.append(float(np.max(abs(f-v))/np.max(abs(v))) if np.max(abs(v)) else 0.)
        results.append(f)
        return v
    Kdirect=K.farfield
    return hook,results,calls

def execute(name,method,n=None,threads=1):
    inc,obs=grid(name)
    record=name+('-'+str(n) if n else '')+'-'+method+('-t'+str(threads) if threads>1 else '')
    dest=Path('raw')/record
    tmp=Path(os.environ['R'])
    hook,results,calls=project_store()
    checks=[];orig=model.b.sweep.solve;index=0;sp.trace.clear()
    def capture(fac,rhs,*args,**kw):
        nonlocal index
        tag=name+'-'+str(index)
        def job(m):return tmp/(tag+'-'+m+'.npz')
        inp=rhs.copy()
        x=orig(fac,rhs,*args,**kw)
        if method=='dense':
            for mode in ['standard','weighted']:
                path=job(mode)
                if n or threads>1 or not path.exists():continue
                with np.load(path,allow_pickle=False) as data:
                    assert np.array_equal(inp,data['b'])
                    y=data['x'];ret=data['res']
                residual=inp-fac.a@y
                stats=dict(pol=['VV','HH'][index],method=mode)
                for key,r in [('total',residual),('retained',ret),('operator',residual-ret)]:
                    ph,eq=fac.backward_errors_by_column(y,inp,r)
                    stats[key]=dict(physical=ph.tolist(),equilibrated=eq.tolist())
                checks.append(stats)
        elif not n and threads==1:
            np.savez(job(method),b=inp,x=x,res=inp-fac.a.matmul(x))
        index+=1
        return x
    with patch.object(model.b.sweep,'solve',capture),patch.object(K,'farfield',hook):
        fields,rec=model.run(name,method,inc,obs,n=n,threads=threads)
    assert index==2 and len(results) in (2,3,4), (index,len(results))
    # Compare two implementations on identical density arrays, including both potentials.
    # Reconstruct their returned fields only when addition is the complete final operation.
    rec.update(components=calls,trace=sp.trace,checks=checks)
    if len(results)==4:other=np.stack([results[0]+results[1],results[2]+results[3]],axis=-1)
    elif len(results)==2:other=np.stack(results,axis=-1)
    else:raise AssertionError('Use independent full candidate solve for this formulation')
    print(record,rec['backend'],rec['gate'],len(results),np.max(abs(other-fields)/abs(fields).max(axis=(0,1))),len(checks),flush=True)
    assert (abs(other-fields)/abs(fields).max(axis=(0,1))).max()<1e-9
    assert np.isfinite(other).all()
    with dest.with_suffix('.json').open('x') as f:json.dump(rec,f,allow_nan=False,indent=1)
    np.savez_compressed(dest.with_suffix('.npz'),inc=inc,obs=obs,fields=fields,spectral=other)
if __name__=='__main__':execute(sys.argv[1],sys.argv[2],*[int(x) or None for x in sys.argv[3:]])
