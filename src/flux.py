"""Operator-only sensitivity on a dense coefficient replay. No solver result is replaced."""
import sys,os,json,time,gc
from pathlib import Path
import numpy as np
from scipy.linalg import qr
import controls
from flux_ref import execute
from ghost_backend.compressed import hmatrix as hm
from unittest.mock import patch

def dot(z,x):
    return np.einsum('ij,ij->j',z,x)

def update(E,count):
    """Use a column strip and oversampled pivot rows to approximate the residual of this subblock."""
    m,n=E.shape
    c=min(m//2,n,count)
    if c<1:return None
    keys=np.arange(c)*n//c+n//(2*c)
    U=E[:,keys]
    _,_,p=qr(U.T,mode='economic',pivoting=True,check_finite=False)
    rows=p[:min(3*c,m)]
    V=np.linalg.pinv(U[rows],rcond=1.e-3)@E[rows,:]
    return U,V,int(m*c+len(rows)*(n-c))

def stats(e,ref):
    peak=max(abs(ref))
    ratio=(ref+e)/ref
    return dict(field=float(max(abs(e))/peak),miss=int(np.count_nonzero(abs(e)>1.e-10*peak)),
             db=float(max(abs(20*np.log10(abs(ratio))))),phase=float(max(abs(np.angle(ratio,deg=True)))),
             worst=int(np.argmax(abs(e))))

def inspect(t,A,x,z,ref,Ax,tag,seed,tm):
    n=t.n//4
    assert t.n==4*n
    start=time.perf_counter()
    hx=t.matmul(x)
    E=hx-Ax
    base=dot(z,E)
    inner=dot(z[2*n:3*n],E[2*n:3*n])
    del E,hx
    part=np.zeros((4,len(ref)),complex)
    changes=[np.zeros((n,len(ref)),complex) for k in (4,12)]
    requests=[0,0];storage=[0,0]
    energy=[0.,0.,0.]
    t0=time.perf_counter()
    touched=0
    for block in t.far:
        row=t.order[block.start:block.stop]
        mask=(row>=2*n)&(row<3*n)
        if not mask.any():continue
        touched+=1
        rr=row[mask]
        cc=t.order[block.columns]
        err=block.u[mask]@block.v-A[np.ix_(rr,cc)]
        energy[0]+=float(np.vdot(err,err).real)
        for j in range(4):
            take=cc//n==j
            if take.any():
                part[j]+=dot(z[rr],err[:,take]@x[cc[take]])
        for q,k in enumerate((4,12)):
            fit=update(err,k)
            if fit is None:continue
            u,v,c=fit
            changes[q][rr-2*n]+=u@(v@x[cc])
            r=err-u@v
            energy[q+1]+=float(np.vdot(r,r).real)
            storage[q]+=u.nbytes+v.nbytes
            requests[q]+=c
    shifts=[dot(z[2*n:3*n],p) for p in changes]
    b=int(np.argmax(abs(base)))
    result=dict(case=tag,seed=seed,arcs=touched,seconds=tm,diagnostic=time.perf_counter()-start,
        list_entries=t.fetch_entries,bytes=t.bytes,maxrank=max(p.rank for p in t.far),
        sampled=float(t.sampled_row_error),min_relative=float(min(abs(ref))/max(abs(ref))),
        extra_entries=requests,extra_bytes=storage,
        frob=[float(np.sqrt(v)) for v in energy],base=stats(base,ref),exact_inner=stats(base-inner,ref),
        source_closure=float(max(abs(inner-part.sum(axis=0)))/max(abs(ref))),
        source_peak=[float(max(abs(p))/max(abs(ref))) for p in part],
        aligned=[float((p[b]/base[b]).real) for p in part],
        exact_source=[stats(base-p,ref)['field'] for p in part],
        k4=stats(base-shifts[0],ref),k12=stats(base-shifts[1],ref))
    print(tag,seed,'%.1fs'%tm,*[format(result[k]['field'],'.2g') for k in ['base','exact_inner','k4','k12']],flush=True)
    with open(f'flux/{tag}-{seed}.json','x') as f:json.dump(result,f,allow_nan=False)

class Captured(Exception):pass
def run(tag,path):
    A=np.load(path/'A.npy',mmap_mode='r')
    with np.load(path/'sol.npz') as s:
        x,z,ref=s['x'],s['z'],s['field']
    Ax=A@x
    os.environ.update(GHOST_HMATRIX_EXPERIMENT='weighted',ALLOW='0.25',BALANCE='2',STUDY_VARIANT='base')
    controls.tune(hm,'x2_1',{})
    native=hm._assemble
    def capture(oracle,targets):
        assert len(targets)==1
        t=targets[0]
        assert t.oracle.layout['polarization']=='TM' and A.shape==t.shape
        assert t.oracle.layout['dof_map'][1,'minus']==(len(A)//2,len(A)//4)
        def query(rows,cols):
            v=A[np.ix_(rows,cols)]
            return v,np.zeros(v.shape,float)
        import random
        from types import SimpleNamespace
        with patch.object(oracle,'get_with_error',query):
            for seed in [33,41,61,32,34,35,36,37,38,39,40,42,43,44,45,46,47,48,49,50]:
                hm.secrets=SimpleNamespace(randbits=random.Random(923641).getrandbits)
                t1=hm.HMatrixOperator(oracle,t.coordinates,t.radius,t.leaf,t.eta,t.tolerance,t.budget,seed=seed,assemble=False)
                start=time.perf_counter()
                native(oracle,[t1])
                inspect(t1,A,x,z,ref,Ax,tag,seed,time.perf_counter()-start)
                del t1
                gc.collect()
        raise Captured
    with patch.object(hm,'_assemble',capture):
        try:execute(tag,True)
        except Captured:return
    raise RuntimeError('no assembly')
if __name__=='__main__':run(sys.argv[1],Path(sys.argv[2]))
