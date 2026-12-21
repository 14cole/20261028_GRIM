"""Untimed controls. Retain complete solutions locally only until the dense check."""
import os,hashlib
import numpy as np
from panel import errors

def digest(x):return hashlib.sha256(x.tobytes()).hexdigest()
def attach(sweep,mode,arm,tmp,batches,opts):
    reference=arm=='ref'
    if reference:
        opts.update(factorization='dense',rhs_compression='off',dense_residual_storage='memory',
                    ram_budget_gib=float(os.environ['AUDIT_CAP']))
        if 'AUDIT_THREADS' in os.environ:
            n=int(os.environ['AUDIT_THREADS'])
            opts.update(assembly_threads=n,blas_threads=n)
    orig=sweep.solve
    def capture(factor,rhs,*a,**kwargs):
        i=len(batches)
        b=rhs.copy()
        x=orig(factor,rhs,*a,**kwargs)
        assert x.shape==b.shape and np.isfinite(b).all() and np.isfinite(x).all()
        rec=dict(b=digest(b),x=digest(x),shape=list(x.shape))
        if reference:
            assert factor.a.dtype==np.complex128 and factor.a.ndim==2 and factor._condition_scaling is not None
            rec['precision']=str(factor.a.dtype)
            for key in ('base','trial'):
                path=tmp/f'{key}{i}.npy'
                if path.exists():
                    y=np.load(path,allow_pickle=False)
                    assert y.shape==b.shape
                    rr=b-factor.a@y
                    p,e=factor.backward_errors_by_column(y,b,rr)
                    assert np.isfinite(p).all() and np.isfinite(e).all()
                    rec[key]=dict(physical=float(p.max()),scaled=float(e.max()),
                        p_over=int(sum(p>1e-12)),e_over=int(sum(e>1e-12)),either=int(sum((p>1e-12)|(e>1e-12))),
                        relative=float(np.linalg.norm(y-x)/np.linalg.norm(x)))
                    del y,rr
        else:
            with (tmp/f'{arm}{i}.npy').open('xb') as fd:np.save(fd,x,allow_pickle=False)
        batches.append(rec)
        return x
    sweep.solve=capture
def compare(tmp,record):
    ref=np.load(tmp/'ref.npy',allow_pickle=False)
    for arm,d in record.items():
        if arm=='ref' or d.get('error'):continue
        x=np.load(tmp/(arm+'.npy'),allow_pickle=False)
        d['vs_dense']=errors(x,ref)
        d['vs_dense']['below60']=int((abs(ref)<abs(ref).max(axis=0)*1e-3).sum())
        baseline=record['ref']
        d['reference_mesh']=d['mesh']==baseline['mesh'] and d['scene']==baseline['scene']
        d['reference_batches']=len(d['batches'])==len(baseline['batches']) and all(
            b['b']==z['b'] and b['shape']==z['shape'] for b,z in zip(d['batches'],baseline['batches']))
