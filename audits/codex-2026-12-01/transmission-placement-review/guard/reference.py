"""Direct two-dimensional Gauss quadrature of the unsplit Hankel kernel on the literal pair.

Form the numerator n dot (x-y) from affine coefficients in high precision before
any quadrature. For nearly collinear disjoint panels, evaluating the normal dot
product of rounded world coordinates can bury the answer in rounding error.
"""
from pathlib import Path
import os,sys,json
import numpy as np
from scipy.special import roots_legendre,hankel2
import mpmath as mp
mp.mp.dps=80

def full_reference(z,order):
    coords=[np.asarray(z[k]).ravel() for k in ('op0','op1','sp0','sp1','on','sn')]
    op0,op1,sp0,sp1,on,sn=[[mp.mpf(float(v)) for v in vec] for vec in coords]
    dr=lambda a,b:[aa-bb for aa,bb in zip(a,b)]
    d0,dy,dx=dr(op0,sp0),dr(sp1,sp0),dr(op1,op0)
    jac=float(mp.norm(dx)*mp.norm(dy))
    nn=on if z['obs_normal_deriv'] else sn
    k=complex(z['k']);sgn=1 if z['obs_normal_deriv'] else -1
    c0,cx,cy=[float(mp.fdot(nn,v)) for v in (d0,dx,dy)]
    nod,w=roots_legendre(order);q=(1+nod)/2;w=w/2
    weights=np.stack([w*q**a for a in range(int(z['degree'])+1)])
    delta=[float(d0[d])+q[:,None]*float(dx[d])-q[None,:]*float(dy[d]) for d in range(2)]
    r=np.hypot(*delta);num=c0+q[:,None]*cx-q[None,:]*cy
    s= .25j*hankel2(0,k*r)
    v=sgn*(-.25j*k)*hankel2(1,k*r)/r*num
    return np.array([weights@s@weights.T,weights@v@weights.T])*jac

def geometric(z):
    p0,p1,q0,q1=[list(map(lambda x:mp.mpf(float(x)),np.ravel(z[n]))) for n in ('op0','op1','sp0','sp1')]
    diff=lambda a,b:[x-y for x,y in zip(a,b)]
    dot=mp.fdot
    cross=lambda a,b: a[0]*b[1]-a[1]*b[0]
    v,w=diff(p1,p0),diff(q1,q0)
    tang=[x/mp.norm(w) for x in w]
    return dict(observation_length=float(mp.norm(v)),source_length=float(mp.norm(w)),gap_end_to_end=float(mp.norm(diff(p1,q0))),outer_heights=[float(cross(tang,diff(x,q0))) for x in (p0,p1)],sine_angle=float(cross(v,w)/mp.norm(v)/mp.norm(w)))

if __name__=='__main__':
    z=dict(np.load(sys.argv[1]));out=Path(sys.argv[2])
    vals={str(order):full_reference(z,order) for order in (64,128,256,512)}
    ref=vals['512']
    norm=lambda a:np.linalg.norm(a.reshape(2,-1),axis=1)
    rec=dict(geometry=geometric(z),norm=norm(ref).tolist(),absolute_spread={key:norm(row-ref).tolist() for key,row in vals.items()})
    print(rec)
    np.savez_compressed(out.with_suffix('.npz'),**vals);out.with_suffix('.json').write_text(json.dumps(rec,indent=2)+'\n')
