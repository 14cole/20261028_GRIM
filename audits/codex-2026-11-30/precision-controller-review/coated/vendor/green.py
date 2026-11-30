"""Numerical Green constraints and pivoted QR extracted without algorithmic change from 2508753, guard/experiment.py and guard-ordinary/measure.py."""
import numpy as np
from scipy import linalg,special
from scipy.stats import qmc
from numpy.polynomial.legendre import leggauss,legvander

def inside_distance(x,v):
    """Return winding parity and shortest Euclidean distance to every literal boundary edge."""
    a=v
    e=np.roll(v,-1,axis=0)-v
    y=x[:,None,:]-a
    t=np.clip(np.einsum("pnd,nd->pn",y,e)/np.sum(e*e,axis=1),0,1)
    distance=np.linalg.norm(y-t[:,:,None]*e,axis=2).min(axis=1)
    within=np.zeros(len(x),bool)
    for i,edge in enumerate(e):
        if edge[1]!=0:
            a0=a[i]
            within ^= ((a0[1]>x[:,1])!=((a0[1]+edge[1])>x[:,1])) & (x[:,0]<a0[0]+(x[:,1]-a0[1])*edge[0]/edge[1])
    return within,distance


def points(vout,vin,seed,counts):
    lo=vout.min(axis=0); hi=vout.max(axis=0); span=hi-lo
    x=lo-.32*span+1.64*span*qmc.Halton(2,scramble=True,seed=seed).random(512)
    ino,do=inside_distance(x,vout)
    inc,dc=inside_distance(x,vin)
    safe=(do>.025*min(span)) & (dc>.025*min(span))
    result={}
    for group,mask,number in zip(("core","annulus","outside"),(ino&inc,ino&~inc,~ino&~inc),counts):
        result[group]=x[safe&mask][:number]
        if len(result[group])!=number: raise ValueError("Insufficient points at the chosen distance.")
    return result


def potentials(mesh,k,x,order):
    """Independent quadrature of each panel interpolant at nonsingular targets."""
    q,w=leggauss(order)
    basis=legvander(q,mesh.order-1)@np.linalg.inv(legvander(2*mesh.t-1,mesh.order-1))
    delta=mesh.ends-mesh.starts
    z=mesh.starts[:,None,:]+.5*(q+1)[None,:,None]*delta[:,None,:]
    d=x[:,None,None,:]-z
    r=np.linalg.norm(d,axis=3)
    normal=np.einsum("gpqd,pd->gpq",d,mesh.panel_normal)/r
    weights=mesh.lengths[:,None]*w[None,:]/2
    slp=-.25j*special.hankel2(0,k*r)*weights
    dlp=-.25j*k*special.hankel2(1,k*r)*normal*weights
    return tuple((v@basis).reshape(len(x),-1) for v in (slp,dlp))


def constraints(o,c,k,k1,beta,pol,x,d,order,selector):
    n,m=len(o.z),len(c.z)
    p=np.vstack([x["core"],x["annulus"]])
    s,t=potentials(o,k,p,order)
    air=np.column_stack([-t,k*s,np.zeros((len(p),m))])
    targets=np.exp(1j*k*p@d)
    p=np.vstack([x["core"],x["outside"]])
    so,do=potentials(o,k1,p,order)
    sc,dc=potentials(c,k1,p,order)
    shell=np.column_stack([-do,beta*k*so,dc if pol=="TE" else -k*sc])
    empty=np.zeros((len(shell),d.shape[1]),complex)
    if selector=="air_only":return air,targets
    if selector=="shell_outside_only":return shell[len(x["core"]):],empty[len(x["core"]):]
    if selector=="both_without_core":return np.vstack([air[len(x["core"]):],shell[len(x["core"]):]]),np.vstack([targets[len(x["core"]):],empty[len(x["core"]):]])
    return np.vstack([air,shell]),np.vstack([targets,empty])


def guarded_solve(A,B,C,G):
    """Column-scaled pivoted QR, using the same Householder factors for all 180 directions."""
    E=np.vstack([A,C])
    F=np.asfortranarray(np.vstack([B,G]))
    scale=np.linalg.norm(E,axis=0)
    qr0=np.asfortranarray(E/scale)
    _,_,_,w,info=linalg.lapack.zgeqp3(qr0,lwork=-1)
    assert info==0
    qr,jpvt,tau,_,info=linalg.lapack.zgeqp3(qr0,lwork=int(w[0].real),overwrite_a=True)
    assert info==0
    rcond,info=linalg.lapack.ztrcon(qr[:len(scale),:],norm='1',uplo='U')
    assert info==0 and rcond>0
    _,w,info=linalg.lapack.zunmqr('L','C',qr,tau,F,lwork=-1)
    assert info==0
    transformed,_,info=linalg.lapack.zunmqr('L','C',qr,tau,F,lwork=int(w[0].real),overwrite_c=True)
    assert info==0
    permuted=linalg.solve_triangular(qr[:len(scale),:],transformed[:len(scale)],check_finite=False)
    x=np.empty_like(permuted)
    x[jpvt-1]=permuted
    return x/scale[:,None],float(1/rcond)


