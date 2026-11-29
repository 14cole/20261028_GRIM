"""Scalar TM combined-field Nyström collocation on exact straight edges.

Gauss-Legendre panel nodes carry polynomial densities. Near/self interactions
integrate the Lagrange basis at oversampled points clustered about the closest
point. All far interactions use the ordinary panel Gauss rule.
"""
import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.special import hankel2


def legendre_unit(order):
    x,w=leggauss(order)
    return (x+1)/2,w/2


def lagrange(x,nodes):
    vandermonde=np.polynomial.legendre.legvander(2*nodes-1,len(nodes)-1)
    test=np.polynomial.legendre.legvander(2*x-1,len(nodes)-1)
    return test@np.linalg.inv(vandermonde)


def panel_operators(vertices,k,p,depth=0,q=24,near=0.9):
    """Vertices in counterclockwise order, last vertex joins the first."""
    if depth:
        left=2.**(-np.arange(depth,0,-1))
        breaks=np.unique(np.r_[0,left,1-left,1])
    else:
        breaks=np.array([0.,1.])
    nodes,w=legendre_unit(p)
    u,wu=legendre_unit(q)
    starts=[];ends=[]
    for start,stop in zip(vertices,np.roll(vertices,-1,axis=0)):
        t=start+(stop-start)*breaks[:,None]
        starts.extend(t[:-1]);ends.extend(t[1:])
    starts=np.asarray(starts);delta=np.asarray(ends)-starts
    lengths=np.linalg.norm(delta,axis=1)
    panel_normals=np.column_stack((delta[:,1],-delta[:,0]))/lengths[:,None]
    z=(starts[:,None,:]+nodes[:,None]*delta[:,None,:]).reshape(-1,2)
    weights=(lengths[:,None]*w).ravel()
    normal=np.repeat(panel_normals,p,axis=0)
    owner=np.repeat(np.arange(len(starts)),p)
    A=np.empty((len(z),len(z)),complex)
    for idx,(a,d,n,L) in enumerate(zip(starts,delta,panel_normals,lengths)):
        sl=slice(p*idx,p*(idx+1))
        # Signed offset of target from the source's infinite line and
        # dimensionless along-panel abscissa eliminate self-row cancellation.
        t=((z-a)@d)/L**2
        signed=(z-a)@n
        signed[owner==idx]=0.
        t[sl]=nodes
        nearest=t.clip(0,1)
        distance=np.hypot(L*(t-nearest),signed)
        far=distance>near*L
        if np.any(far):
            rr=np.hypot(L*(t[far,None]-nodes),signed[far,None])
            vals=-.25j*k*hankel2(1,k*rr)*signed[far,None]/rr + .25*k*hankel2(0,k*rr)
            A[far,sl]=vals*(w*L)
        close=~far
        # Map each half around the nearest point with u^4. Gauss nodes never
        # hit u=0. At a segment end one mapped half intentionally has zero weight.
        a0=nearest[close,None]
        offs=np.concatenate((-a0*u**4,(1-a0)*u**4),axis=1)
        coeff=L*np.concatenate((a0*(4*u**3*wu),(1-a0)*(4*u**3*wu)),axis=1)
        tt=a0+offs
        r=np.hypot(L*((t[close,None]-a0)-offs),signed[close,None])
        r[coeff==0]=1.
        ker=.25*k*hankel2(0,k*r)-.25j*k*hankel2(1,k*r)*signed[close,None]/r
        basis=lagrange(tt.ravel(),nodes).reshape(tt.shape+(p,))
        A[close,sl]=np.einsum("ab,abj->aj",coeff*ker,basis)
    A[np.diag_indices_from(A)]+=.5
    return A,z,weights,normal
