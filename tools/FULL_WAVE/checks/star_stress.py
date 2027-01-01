"""Compare pressure, torque and impedance shear with analytic control fields."""
from argparse import ArgumentParser
from dataclasses import replace
from pathlib import Path
from time import perf_counter,process_time

import numpy as np

from .metrics import report
from .star_cases import CASES
from .star_series import em,ETA,quadrature,solve,vectors


AZ = np.array([-73.,2.,18.,57.,94.,131.,169.,281.5])
EL = np.array([61.,0.,-57.,28.,-33.,11.,19.,47.5])


def curvature(shape,v,h=2.e-5):
    """Differentiate the analytic normal about two orthogonal parameter axes."""
    r,n,_ = shape.boundary(v)
    chosen = np.eye(3)[abs(v).argmin(1)]
    def unit(u):
        return u/np.linalg.norm(u,axis=1,keepdims=True)
    u = unit(np.cross(v,chosen))
    def difference(t):
        plus = unit(v+h*t)
        minus = unit(v-h*t)
        delta = shape.boundary(plus)[1]-shape.boundary(minus)[1]
        return (shape.point(plus)-shape.point(minus))/(2*h),delta/(2*h)
    x,dx = difference(u)
    y,dy = difference(np.cross(v,u))
    s = np.stack([dx,dy,np.zeros_like(n)],axis=2)@np.linalg.inv(np.stack([x,y,n],axis=2))
    np.testing.assert_allclose(s,s.transpose(0,2,1),atol=1.e-7/shape.scale)
    return 2*s-np.trace(s,axis1=1,axis2=2)[:,None,None]*np.eye(3)


def probe(shape,load,degree,k,r,pol,a):
    v,w = quadrature(2*degree+3)
    radius,n,ds = shape.boundary(v)
    xyz = v*radius[:,None]
    theta = np.exp(1j*k*((xyz+shape.center)@r.T))
    coef = a[:2*degree*(degree+2)]
    scattered = []
    for pos in range(0,len(v),128):
        sl = slice(pos,pos+128)
        uv = v[sl]
        e,h = em(vectors(uv,degree),uv,k*radius[sl],degree,1.,1.,True)
        scattered.append([op@coef for op in (e,h)])
    def total(i,basis):
        wave = np.concatenate([s[i] for s in scattered])
        return wave.reshape(len(v),3,len(r),2).transpose(0,2,3,1)+theta[:,:,None,None]*basis
    e = total(0,pol)
    h = total(1,np.cross(pol,r[:,None,:]))
    normal = n[:,None,None,:]
    def split(field):
        radial = (field*normal).sum(3,keepdims=True)
        return radial,field-radial*normal
    en,et = split(e)
    hn,ht = split(h)
    def pair(x):
        return x@x.swapaxes(2,3)
    def stress(eps,mu):
        return pair(en)/eps-eps*pair(et)-pair(hn)/mu+mu*pair(ht)
    jump = stress(1.,1.)
    if isinstance(load,tuple):
        jump -= stress(*load)
    def integrate(s):
        return (w*ds)@s.reshape(len(s),-1)
    # Rotation about the look vector mixes V and H, with no change in phase.
    vel = np.cross(r[None],xyz[:,None])
    tilt = np.einsum('ni,nli->nl',n,vel)
    def mixed(field,radial):
        part = (field*vel[:,:,None]).sum(3)
        a = part[:,:,:,None]*radial[:,:,:,0][:,:,None]
        return a+a.swapaxes(2,3)
    tangent = mixed(et,en)-mixed(ht,hn)
    scale = k*k/(4*np.pi)
    def apply(tensor,motion):
        return (scale*integrate(tensor*motion[:,:,None,None])).reshape(-1,2,2)
    values = dict(torque=apply(stress(1.,1.),tilt)+apply(tangent,np.ones_like(tilt)))
    shear = np.zeros_like(jump)
    if load and not isinstance(load,tuple):
        j = np.cross(normal,h)
        matrix = curvature(shape,v)
        shear = (1j*load/(k*ETA))*(j@matrix[:,None]@j.swapaxes(2,3))
    rad = np.einsum('ni,ni->n',xyz,n)[:,None]
    for mode,motion in [('rotation',tilt),('dilation',rad)]:
        values[mode+'_flat'] = apply(jump,motion)
        values[mode] = apply(jump+shear,motion)
    return {label:z[:,[0,1,0,1],[0,1,1,0]] for label,z in values.items()}


def rotate(f):
    d = f[:,2]+f[:,3]
    g = f[:,0]-f[:,1]
    return np.stack([-d,d,g,g],axis=1)


def measure(name,degree):
    shape,load,ghz = CASES[name]
    values = {}
    def save(*args):
        values.update(probe(shape,load,degree,*args))
    def call(s):
        return solve(replace(shape,scale=shape.scale*(1.+s)),load,ghz,AZ,EL,degree)[0]
    start,work = perf_counter(),process_time()
    f,d = solve(shape,load,ghz,AZ,EL,degree,probe=save)
    step = 2.e-5
    up,down = call(step),call(-step)
    ds = (up-down)/(2*step)
    dr = rotate(f)
    def error(key):
        ref = ds if key.startswith('dilation') else dr
        return float(abs(values[key]-ref).max()/abs(ref).max())
    np.savez(Path('scratch')/f'stress-{name}-{degree}.npz',field=f,up=up,down=down,**values)
    report('shear',start,name=name,ghz=ghz,degree=degree,step=step,cpu_s=process_time()-work,
           residual=d,errors={k:error(k) for k in values})


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CASES)
    p.add_argument('--degree',type=int,default=16)
    measure(**vars(p.parse_args()))
