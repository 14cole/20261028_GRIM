"""Full-row audit: every solved column against every exact dense row, and the field against a dense direct-RHS solve."""
import sys,os,json
import run
import numpy as np
from ghost_backend.linalg import sweep as W
from ghost_backend.compressed.scaling import compression_scales
CAP={}
orig=W.solve
def solve(factor,rhs,*a,**k):
    x=orig(factor,rhs,*a,**k)
    CAP.setdefault(id(factor),[factor.a,[],[],factor])
    CAP[id(factor)][1].append(np.array(rhs));CAP[id(factor)][2].append(np.array(x));return x
W.solve=solve
def audit(op,B,X):
    o=op.oracle;n=op.n;r,c,_=compression_scales(o);R=np.zeros(X.shape[1]);E=R.copy();N=S=0.;op_err=op_serr=0.
    xm=abs(X).max(0);xs=(abs(X)/c[:,None]).max(0);step=256
    from ghost_backend.compressed.hmatrix import _Fetcher
    fetch=_Fetcher(o,op.order,lambda:None);B=B[op.order];X=X[op.order];r=r[op.order];c=c[op.order];every=np.arange(n)
    for s in range(0,n,step):
        i=np.arange(s,min(n,s+step));A=fetch(i,every)[0];d=abs(A@X-B[i])
        R=np.maximum(R,d.max(0));E=np.maximum(E,(d*r[i,None]).max(0));aa=abs(A)
        N=max(N,aa.sum(1).max());S=max(S,((aa*c[None]).sum(1)*r[i]).max())
        D=abs(A-op._get_positions(i,every));op_err=max(op_err,D.sum(1).max());op_serr=max(op_serr,((D*c[None]).sum(1)*r[i]).max())
    return dict(phys=float((R/(N*xm+abs(B).max(0))).max()),equil=float((E/(S*xs+(abs(B)*r[:,None]).max(0))).max()),op=op_err/N,ops=op_serr/S,cols=X.shape[1],n=n)
def main(name,s,fs):
    arm=os.path.basename(os.environ['GHOST_ROOT'])
    F,m,w=run.call(name,s,'compressed',1,fs)
    out=dict(case=name,arm=arm,N=m['dense_largest_system'],be=m['linear_backend'],cond=float('%.3g'%m['condition_est_max']),audit=[audit(a,np.hstack(b),np.hstack(x)) for a,b,x,_ in CAP.values() if hasattr(a,'far')])
    ref=f"{run.S}/D-{name}-{s}-{fs}.npy"
    if not os.path.exists(ref):
        CAP.clear();W.solve=orig
        os.environ['GHOST_CPU_RHS_COMPRESSION']='off'
        G,md,_=run.call(name,s,'dense',1,fs);out['dense']=md['linear_backend'];np.save(ref,G)
    else:G=np.load(ref)
    np.save(f"{run.S}/A-{arm}-{name}-{s}-{fs}.npy",F)
    out['field']=[float('%.1e'%(abs(F[:,i]-G[:,i]).max()/abs(G[:,i]).max())) for i in (0,1)]
    db=abs(20*np.log10(abs(F)/abs(G)));out['db']=float('%.1e'%db.max());out['deg']=float('%.1e'%abs(np.angle(F/G,deg=True)).max())
    out['null_db']=float('%.0f'%(20*np.log10((abs(G)/abs(G).max(0)).min())))
    for a in out['audit']:
        for k in('phys','equil','op','ops'):a[k]=float('%.1e'%a[k])
    print(json.dumps(out))
main(sys.argv[1],float(sys.argv[2]),float(sys.argv[3]) if len(sys.argv)>3 else 1.)
