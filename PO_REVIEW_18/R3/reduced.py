"""Least squares for a square complex system with interior observations.

A is already factored. Fit physical residuals H x + b at one point
per four-copy orbit. The sector transform on the surface is unitary.
"""
import numpy as np
from scipy.linalg import lu_solve,svd

def residuals(lu,H,D,d,b,weights):
    D=np.asarray(D)
    n=d.shape[0]
    assert D.shape==(n,) and np.all(D>0) and np.isrealobj(D)
    assert H.shape[1]==n and b.shape==(H.shape[0],d.shape[1])
    u=lu_solve(lu,d,check_finite=False)
    e=H@u+b
    # Ordinary transpose here. F maps a scaled equation residual to an
    # interior field change. No normal matrix or explicit inverse.
    F=lu_solve(lu,H.T,trans=1,check_finite=False).T*D[None,:]
    U,s,Vh=svd(F,full_matrices=False,check_finite=True,lapack_driver='gesdd')
    L=U.conj().T@e
    R=Vh.conj().T
    r={}
    for w in weights:
        assert w>0 and np.isfinite(w)
        a=2.*w
        t=a*s
        # Divide first on the large branch to avoid squaring large values.
        c=np.empty_like(t)
        small=t<=1.
        c[small]=a*t[small]/(1.+t[small]**2)
        v=1./t[~small]
        c[~small]=a*v/(1.+v*v)
        r[w]=-R@(c[:,None]*L)
    return u,r,s
