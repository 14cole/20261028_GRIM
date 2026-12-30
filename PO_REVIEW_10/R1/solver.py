"""Round 10. Interpolate the coupling blocks before the Schur product.
The body factorization, seam flux and impressed fields are retained."""
from pathlib import Path
import os,sys,time,inspect
import numpy as np
from scipy.linalg import qr,solve_triangular,lu_solve
from scipy.sparse import csr_matrix
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def setup():
    sys.path.insert(0,str(ROOT/'PO_REVIEW_8/R4'))
    import fast
    return fast

class Response:
    def __init__(self,seed=810,tol=2e-12):
        self.random=np.random.default_rng(seed)
        self.tol=tol
        self.rows=[]
    def compress(self,C):
        # The left singular vectors live on the ends. Mix the band columns
        # with signed buckets, then pivot on the resulting end rows.
        nr,nc=C.shape
        for w in (80,144,256):
            ix=np.arange(nc)
            p=self.random.permutation(nc)%w
            s=self.random.choice([-1.,1.],size=nc)
            S=csr_matrix((s,(p,ix)),shape=(w,nc))
            Y=S@C.T
            _,r,perm=qr(Y,mode='economic',pivoting=True,check_finite=False)
            rank=int((np.abs(r.diagonal())>self.tol*abs(r[0,0])).sum())
            if rank>=w-12:continue
            # C = L @ B at the selected accuracy. Test a different sketch.
            L=solve_triangular(r[:rank,:rank],r[:rank],check_finite=False).T[np.argsort(perm)]
            B=C[perm[:rank]]
            test=self.random.standard_normal((nc,6))
            truth=C@test
            err=float(np.linalg.norm(truth-L@(B@test))/np.linalg.norm(truth))
            if err < 5.e-10:return L,B,err
        raise ArithmeticError(('rank or test residual outside limit',rank))
    def update(self,lu,C,Ct,h):
        start=time.process_time()
        L,B,err=self.compress(C)
        T,D,err2=self.compress(Ct) if h else (L,B,err)
        mid=time.process_time()
        # Plain transpose pairs +m and -m. Preserve the exact h=0 symmetry.
        y=T.T@lu_solve(lu,L,check_finite=False)
        if not h:y=(y+y.T)*.5
        delta=D.T@(y@B)
        self.rows.append((h,len(B),len(D),err,err2,mid-start,time.process_time()-mid))
        if h%8==0:print('mode, ranks, audits, CPU',self.rows[-1],flush=True)
        return delta

def trial(shape,f,n,end,cap,tag,folder=HERE,seed=810,modify=None):
    mod=setup()
    ds=mod.ds
    g=ds.geo
    if shape=='B':
        g.CASES['full']=(4,[(19+90*i,22,3,27,1.25) for i in range(4)])
        g.TIP_MM=4/ds.long.factor
    elif shape!='A' and modify is None:raise ValueError(shape)
    if modify is not None:modify(ds)
    audit=Response(seed)
    raw=inspect.getsource(ds.solve)
    token='update=Ct.T@lu_solve(lu,C)'
    assert raw.count(token)==1
    if tag!='direct':
        ds.response=audit
        # Use exactly the same driver so the comparison varies one operation.
        exec(raw.replace(token,'update=response.update(lu,C,Ct,h)'),vars(ds))
    original=mod.fixed.compress.run
    def go(n,f,M,**kw):
        kw.update(cap2=cap-8)
        data=original(n,f,cap,**kw)
        data.update(compression=np.asarray(audit.rows),seed=seed,shape=shape,GHz=f)
        return data
    mod.fixed.compress.run=go
    mod.fixed.HERE=folder
    mod.fixed.solve(n,f,end,shape+'_'+tag)

if __name__=='__main__':
    trial(sys.argv[2],*map(int,sys.argv[3:7]),sys.argv[7])
