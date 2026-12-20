"""Actual, unmodified HH solutions. Measure interventions on their operator defects only."""
from pathlib import Path
import os,sys,json,random,time
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from native_ref import b,execute
import controls
from flux import dot,stats,update
from ghost_backend.compressed import hmatrix as hm
from ghost_backend.linalg.workspace import equilibrated_scaling_and_norm_1,equilibrated_backward_errors
def live(tag,path,seed):
    dest=Path(f'native/{tag}-{seed}.json')
    if dest.exists():return
    A=np.load(path/'A.npy',mmap_mode='r')
    with np.load(path/'sol.npz') as s:
        z=s['z']; ref=s['field']; rhs=s['b']
    if seed==33:
        print('starting',tag,len(A),flush=True)
    os.environ.update(GHOST_2D_MIRROR_LU='0',GHOST_HMATRIX_EXPERIMENT='weighted',ALLOW='0.25',BALANCE='2',STUDY_VARIANT='base')
    rec=dict(tag=tag,seed=seed)
    controls.tune(hm,'x2_1',rec)
    controls.nested_flux(rec)
    controls.seed(hm,dict(fitseed=seed))
    hm.secrets=SimpleNamespace(randbits=random.Random(923641).getrandbits)
    orig=b.sweep.solve
    sol=[]
    def hook(f,batch,*args,**kw):
        i=0 if not sol else 256
        assert np.array_equal(batch,rhs[:,i:i+batch.shape[1]])
        xx=orig(f,batch,*args,**kw)
        sol.append(xx)
        if len(sol)==2:
            rec['solve_to_capture']=time.perf_counter()-start
            y=np.column_stack(sol)
            t=f.a
            n=len(A)//4
            assert t.oracle.layout['dof_map'][1,'minus']==(2*n,n)
            scale=equilibrated_scaling_and_norm_1(A)
            assert np.allclose(scale[0],np.load(path/'scale.npy'),rtol=1.e-12,atol=0)
            residual=rhs-A@y
            eq=equilibrated_backward_errors(y,rhs,residual,scale)
            ph=abs(residual).max(axis=0)/(np.linalg.norm(A,np.inf)*abs(y).max(axis=0)+abs(rhs).max(axis=0))
            delta[0]=-dot(z,residual)
            op=residual-(rhs-t.matmul(y))
            inner=dot(z[2*n:3*n],op[2*n:3*n])
            rec.update(eq=float(max(eq)),emiss=int((eq>1e-12).sum()),ph=float(max(ph)),
                       exact_rows=stats(delta[0]+inner,ref),q=t.fetch_entries,retained=t.bytes,
                       rank=max(p.rank for p in t.far))
            exact=np.zeros((n,len(ref)),complex)
            changes=[np.zeros_like(exact),np.zeros_like(exact)]
            extra=[0,0];size=[0,0];counts=0
            for block in t.far:
                rr=t.order[block.start:block.stop]
                cc=t.order[block.columns]
                rows=rr//n==2
                cols=cc//n==2
                if not rows.any() or not cols.any():continue
                rr,cc=rr[rows],cc[cols]
                counts+=len(rr)*len(cc)
                E=block.u[rows]@block.v[:,cols]-A[np.ix_(rr,cc)]
                exact[rr-2*n]+=E@y[cc]
                for q,k in enumerate([4,12]):
                    fit=update(E,k)
                    if fit is None:continue
                    u,v,c=fit
                    changes[q][rr-2*n]+=u@(v@y[cc])
                    extra[q]+=c;size[q]+=u.nbytes+v.nbytes
            def remove(e):return stats(delta[0]+dot(z[2*n:3*n],e),ref)
            rec.update(exact_self=remove(exact),k4=remove(changes[0]),k12=remove(changes[1]),
                       extra_entries=extra,extra_bytes=size,self_entries=counts)
        return xx
    delta=[None]
    start=time.perf_counter()
    with patch.object(b.sweep,'solve',hook):
        v=execute(tag,True)
    val=np.array([complex(m['rcs_amp_real'],m['rcs_amp_imag']) for m in v['samples']])
    assert len(sol)==2 and np.isfinite(val).all()
    rec.update(base=stats(val-ref,ref),closure=float(max(abs(val-ref-delta[0]))/max(abs(ref))),
               gate=bool(v['metadata']['quality_gate']['passed']))
    print(tag,seed,*['%.2g'%rec[k]['field'] for k in ['base','exact_rows','exact_self','k4','k12']],rec['closure'],round(rec['solve_to_capture'],1),flush=True)
    assert rec['closure']<1e-12
    with dest.open('x') as fp:json.dump(rec,fp,allow_nan=False)
if __name__=='__main__':live(sys.argv[1],Path(sys.argv[2]),int(sys.argv[3]))
