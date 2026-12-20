"""Small feasibility study. Return one corrected batch from the shared angular solve."""
import os,sys,json,time,resource,random,hashlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from scipy.linalg import qr
import controls
from native_ref import b,execute
from flux import stats
from ghost_backend.compressed import hmatrix as hm
from ghost_backend.linalg.workspace import equilibrated_scaling_and_norm_1,equilibrated_backward_errors

def build(t,k):
    n=t.n//4
    assert t.oracle.layout['dof_map'][1,'minus']==(2*n,n)
    factors=[]
    for block in t.far:
        rr=t.order[block.start:block.stop]
        cc=t.order[block.columns]
        mask=rr//n==2
        take=cc//n==2
        rr,cc=rr[mask],cc[take]
        c=min(len(rr)//2,len(cc),k)
        if c<1: continue
        keys=np.arange(c)*len(cc)//c+len(cc)//(2*c)
        a,bmat=block.u[mask],block.v[:,take]
        u=a@bmat[:,keys]-t.oracle.get(rr,cc[keys])
        _,_,p=qr(u.T,mode='economic',pivoting=True,check_finite=False)
        rows=p[:min(3*c,len(rr))]
        z=a[rows]@bmat-t.oracle.get(rr[rows],cc)
        z[:,keys]=u[rows]
        v=np.linalg.pinv(u[rows],rcond=1.e-3)@z
        factors.append((rr,cc,u,v))
    return factors

def run(tag,path,seed,k):
    rec=dict(tag=tag,seed=seed,k=k,correction=0.,build=0.,entries=0,storage=0)
    os.environ.update(GHOST_2D_MIRROR_LU='0',GHOST_HMATRIX_EXPERIMENT='weighted',ALLOW='0.25',BALANCE='2',STUDY_VARIANT='base')
    controls.tune(hm,'x2_1',rec)
    controls.nested_flux(rec)
    controls.seed(hm,dict(fitseed=seed))
    hm.secrets=SimpleNamespace(randbits=random.Random(923641).getrandbits)
    orig=b.sweep.solve
    sol=[];initial=[];factors=[]
    def hook(f,batch,*args,**kw):
        x=orig(f,batch,*args,**kw)
        if f.a.oracle.layout["polarization"]!="TM":return x
        initial.append(x)
        if not sol:
            t=f.a
            before=t.oracle.entries
            rec['fetched']=t.fetch_entries
            rec['bytes']=t.bytes
            if k:
                tick=time.process_time()
                factors.extend(build(t,k))
                rec.update(build=time.process_time()-tick,entries=t.oracle.entries-before,
                    storage=sum(u.nbytes+v.nbytes+r.nbytes+c.nbytes for r,c,u,v in factors))
        if k:
            t0=time.process_time()
            r=np.zeros_like(x)
            for rr,cc,u,v in factors:r[rr]+=u@(v@x[cc])
            factor=f.factor
            x=x+f.inverse(r)
            assert factor is f.factor
            rec['correction']+=time.process_time()-t0
        sol.append(x)
        return x
    t=time.perf_counter();c=time.process_time()
    with patch.object(b.sweep,'solve',hook):v=execute(tag,True)
    rec.update(cpu=time.process_time()-c,seconds=time.perf_counter()-t,
               peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    val=np.array([complex(m['rcs_amp_real'],m['rcs_amp_imag']) for m in v['samples']])
    assert len(sol)==2 and np.isfinite(val).all()
    with np.load(path/'sol.npz') as s:
        ref=s['field']; rhs=s['b']
    A=np.load(path/'A.npy',mmap_mode='r')
    sc=equilibrated_scaling_and_norm_1(A)
    assert np.allclose(sc[0],np.load(path/'scale.npy'),rtol=1.e-12,atol=0.)
    y=np.column_stack(sol)
    res=rhs-A@y
    eq=equilibrated_backward_errors(y,rhs,res,sc)
    ph=abs(res).max(axis=0)/(np.linalg.norm(A,np.inf)*abs(y).max(axis=0)+abs(rhs).max(axis=0))
    rec.update(eq=float(max(eq)),emiss=int((eq>1e-12).sum()),ph=float(max(ph)),agreement=stats(val-ref,ref),
               initial=hashlib.sha256(np.column_stack(initial).tobytes()).hexdigest(),gate=bool(v['metadata']['quality_gate']['passed']))
    print(tag,seed,k,'%.3g'%rec['agreement']['field'],'%.3g'%rec['eq'],round(rec['cpu'],1),round(rec['build'],2),round(rec['correction'],2),flush=True)
    with Path(f'correction/{tag}-{seed}-k{k}.json').open('x') as fp:json.dump(rec,fp,allow_nan=False)
if __name__=='__main__':run(sys.argv[1],Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]))
