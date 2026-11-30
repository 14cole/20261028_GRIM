"""Evaluate the boundary equation with a different integrator at unused points."""
from pathlib import Path
import json
import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy import special
from methods import edge_basis,incident

root=Path(__file__).resolve().parent
def audit(k,coef,angles,quadrature):
    test_t=np.pi*(np.arange(43)+0.318)/(43+0.14)
    q,w=leggauss(quadrature)
    pieces=max(12,int(np.ceil(k*np.pi/14)))
    h=np.pi/(2*pieces)
    a=2*h*np.arange(pieces)
    ti=(a[:,None]+h*(1+q)).ravel()
    def current(t):
        u=incident(t,k,angles)
        return edge_basis(t,k,15)@coef + 2j*k*np.sin(t)[:,None]*np.abs(np.sin(angles))[None,:]*u
    def kernel(dst,src):
        d=k*2*np.abs(np.sin((dst-src)/2)*np.sin((dst+src)/2))
        return -.25*special.y0(d)+.25j*special.j0(d)
    w2=np.tile(h*w,pieces)
    weights=kernel(test_t[:,None],ti[None,:])*w2
    own=np.minimum((test_t/(2*h)).astype(int),pieces-1)
    for i,j in enumerate(own):
        weights[i,j*quadrature:(j+1)*quadrature]=0.0
    values=weights@current(ti)
    u=(q+1)/2
    for i,j in enumerate(own):
        target=test_t[i]
        for length in (a[j]-target, a[j]+2*h-target):
            delta=length*u**4
            dist=k*2*np.abs(np.sin(delta/2)*np.sin(target+delta/2))
            green=-.25*special.y0(dist)+.25j*special.j0(dist)
            wq=2*abs(length)*u**3*w
            values[i]+= (green*wq)@current(target+delta)
    return values+incident(test_t,k,angles)
if __name__=='__main__':
    records={}
    for k in (8,32,96,192,500,960):
        with np.load(root/f'results/k{k}-hna-1.npz') as z:
            residual=audit(k,z['coefficients'],z['angles_rad'],32)
            checked=audit(k,z['coefficients'],z['angles_rad'],48)
        err=abs(checked);ii,jj=np.unravel_index(err.argmax(),err.shape)
        records[k]=dict(max_boundary_residual=float(err.max()),rms=float(np.mean(err**2)**.5),
            worst_angle_deg=int(jj),max_quadrature_change=float(abs(checked-residual).max()))
        print(k,records[k],flush=True)
    (root/'heldout.json').write_text(json.dumps(records,indent=2)+'\n')
