"""First variation of isolated constant-material interfaces on two facing spheres."""
from argparse import ArgumentParser
from dataclasses import replace
from pathlib import Path
from time import perf_counter,process_time

import numpy as np

from fullwave import solver
from fullwave.alignment import align
from fullwave.assembly import quadrature
from fullwave.native import project
from fullwave.symmetry import fold_looks
from fullwave.topology import normals,norm
from . import gaps
from .metrics import report
from .shape_variation import reaction
from .traction import collect,restore
from .traction_cases import LEVELS,pair


def controls(kind,mm):
    """Converge the derivative against perturbation size and azimuthal bandwidth."""
    balls,_ = gaps.model(kind,mm*.001)
    degree = 96 if mm<1. else 48
    az = np.repeat(gaps.AZ,len(gaps.EL))
    el = np.tile(gaps.EL,len(gaps.AZ))
    start,work = perf_counter(),process_time()
    def value(h,band):
        obj = [replace(b,radius=b.radius*(1.+h)) for b in balls]
        return gaps.fields(obj,gaps.GHZ,az,el,degree=degree,band=band,
                           extra=band-4,rotation=gaps.ROT)
    def difference(h,band):
        return (value(h,band)-value(-h,band))/(2.*h)
    coarse = difference(2.e-5,11)
    fine = difference(1.e-5,14)
    peak = float(abs(fine).max())
    error = float(abs(coarse-fine).max()/peak)
    assert np.isfinite(error) and peak>0.
    label = f'{kind}-{mm:g}'
    np.savez(Path('scratch')/f'radius-{label}.npz',coarse=coarse,scale=fine)
    report('derivative',start,label=label,kind=kind,mm=mm,degree=degree,
           cpu_s=process_time()-work,peak_m=peak,relative=error)


def heights(t,sign,cad,ids,centers,rule):
    """Compare signed distance to input facets with exact radial motion."""
    n = normals(t)*sign[:,None]
    x = rule[:,:3]@t
    owner = norm(x.mean(1)[:,None]-centers).argmin(axis=1)
    relative = x-centers[owner,None]
    dot = lambda delta: np.einsum('tqi,ti->tq',delta,n)
    assert dot(relative).min()>0.
    radial = relative/norm(relative)[:,:,None]
    hits = np.empty_like(x)
    for j in range(2):
        use = owner==j
        pos = x[use]
        y,indices = project(cad[ids==j],pos.reshape(-1,3))
        assert indices.min()>=0
        hits[use] = y.reshape(pos.shape)
    return dict(surface=dot(hits-x),smooth=dot(gaps.R*radial-relative),
                scale=dot(relative)),owner


def weighted(t,k,rule,velocities,internal):
    """Integrate the normal traction jump on each face."""
    b = t-t.mean(1,keepdims=True)
    basis = (rule[:,:3]@b)[:,:,None]-b[:,None]
    area = .5*norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    mass = .25*k*k*(basis@basis.swapaxes(-2,-1))
    e = h = 0.
    ie = ih = 0.
    if internal is not None:
        active,eps,mu = internal
        triple = lambda a: a[:,None,None]
        e,h = triple(active*eps),triple(active*mu)
        ie,ih = triple(active/eps),triple(active/mu)
    p,q = {},{}
    for name,y in velocities.items():
        weights = y*rule[None,:,3]/(4.*np.pi*area[:,None])
        c = weights.sum(1)[:,None,None]
        g = np.einsum('tq,tqij->tij',weights,mass)
        p[name] = (1.-h)*g-(1.-ie)*c
        q[name] = (e-1.)*g+(1.-ih)*c
    return p,q


def measure(kind,mm,level):
    mesh,ghz,az,el,data,media,truth,meta = pair(kind,mm)
    opt = dict(threads=1,angular_interpolation=False,**LEVELS[level])
    label = f'{kind}-{mm:g}-{level}'
    values,stats = [],[]
    start,work = perf_counter(),process_time()
    cad,frame = align(mesh[0],solver.Options(**opt))
    balls,_ = gaps.model(kind,mm*.001)
    centers = np.array([b.center for b in balls])@gaps.ROT.T
    if frame is not None:
        centers = (centers-frame.origin)@frame.axes
    def observe(p,r,pol,x,f,inner,threads):
        tic = perf_counter()
        unfold = fold_looks(p.symmetry,p.k,r,pol)[2]
        v = dict(field=f.copy())
        t = p.mesh.triangles
        rule = quadrature('twelve')
        z,owner = heights(t,p.probe_sign,cad,mesh[1],centers,rule)
        if inner is not None and inner[0].any():
            assert np.array_equal(p.mesh.block,owner)
        pe,pm = weighted(t,p.k,rule,z,inner)
        delta = reaction(p.electric,x,pe)
        if p.magnetic is not None:
            other = reaction(p.magnetic,x,pm)
            for key,a in delta.items():
                a += other[key]
        for key,a in delta.items():
            v[key] = unfold(a)[:,[0,1,0,1],[0,1,1,0]]
        return v,dict(extra_s=perf_counter()-tic,storage=x.nbytes,
                      height_m={k:float(abs(z[k]).max()) for k in ('surface','smooth')})
    with collect(media,values,stats,observer=observe):
        out = solver.solve(mesh,[ghz],az,el,**data,options=opt,progress=None)
    v, = values
    d, = out.diagnostics
    restore(v,np.repeat(az,len(el)),np.tile(el,len(az)),ghz,d)
    np.testing.assert_allclose(v['field'],out.field.reshape(-1,4),atol=1.e-12*abs(v['field']).max())
    with np.load(Path('scratch')/f'radius-{kind}-{mm:g}.npz') as ref:
        scale = ref['scale']
    np.savez(Path('scratch')/f'motion-{label}.npz',**v)
    err = float(abs(v['scale']-scale).max()/abs(scale).max())
    report('moving',start,label=label,ghz=ghz,level=level,options=opt,**meta,**stats[0],
           details=d,cpu_s=process_time()-work,scale_error=err)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=gaps.LOAD)
    p.add_argument('mm',type=float)
    p.add_argument('level',choices=('control','tiny','mid'))
    a = p.parse_args()
    if a.level=='control':
        controls(a.kind,a.mm)
    else:
        measure(**vars(a))
