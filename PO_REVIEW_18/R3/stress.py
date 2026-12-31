"""Controlled spectra expose the stability limit of the inverse-based route."""
import numpy as np
import pandas as pd
from scipy.linalg import qr,solve_triangular,lu_factor,lu_solve,lstsq
from reduced import residuals

def norm(x):
    return np.linalg.norm(x)

def rel(x,y):
    return norm(x-y)/norm(y)

def tall(T,B):
    Q,R=qr(T, mode='economic')
    return solve_triangular(R,Q.conj().T@B)

def example():
    rng=np.random.default_rng(1803)
    n=96
    def random(k,l):
        return (rng.normal(size=(k,l))+1j*rng.normal(size=(k,l)))/np.sqrt(2.)
    U=qr(random(n,n))[0]
    H=random(24,n)/np.sqrt(n)
    G=random(12,n)/np.sqrt(n)
    D=np.geomspace(.002,.018,n)
    d=random(n,20)*D[:,None]
    b=random(len(H),20)
    held=random(len(G),20)
    out=[]
    for cond in (1.,1.e2,1.e4,5.11e6,1.e8,1.e10,1.e12,1.e14):
        # Complex symmetric, one weak singular value and all others equal.
        sigma=np.full(n,.01)
        sigma[-1]/=cond
        A=(U*sigma)@U.T
        lu=lu_factor(A)
        u,r,s=residuals(lu,H,D,d,b,[1.])
        alpha=2.
        T=np.vstack([A/D[:,None],alpha*H])
        B=np.vstack([d/D[:,None],-alpha*b])
        x=tall(T,B)
        svd,sse,rank,values=lstsq(T,B,lapack_driver='gelsd')
        assert rank==n and rel(svd,x)<1.e-11
        y=lu_solve(lu,d+D[:,None]*r[1.])
        # Test a direct Gram solve without trying to fix rounded-away pivots.
        F=lu_solve(lu,H.T,trans=1).T*D[None,:]
        S=F@F.conj().T+np.eye(len(H))/alpha**2
        ee=H@u+b
        try:
            dy=-F.conj().T@np.linalg.solve(S,ee)
            yg=lu_solve(lu,d+D[:,None]*dy)
            ge=rel(yg,x)
        except np.linalg.LinAlgError:
            ge=np.inf
        def field(v):
            return -np.sum(d*v,axis=0)/(4*np.pi)
        grad=T.conj().T@(T@y-B)
        out.append(dict(target=cond,plain=np.linalg.cond(A),tall=values[0]/values[-1],
            transfer=s[0],gram=ge,plain_norm=norm(u),qr_svd=rel(svd,x),current=rel(y,x),
            field=rel(field(y),field(x)),fit=rel(H@y+b,H@x+b),
            held=rel(G@y+held,G@x+held),
            residual=rel((A@y-d)/D[:,None],r[1.]),
            gradient=norm(grad)/norm(T.conj().T@B),
            objective_change=norm(T@y-B)**2/norm(T@x-B)**2-1))
    return pd.DataFrame(out)

if __name__=='__main__':
    print(example().to_string(index=False))
