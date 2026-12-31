"""Scattering at low material contrast on a sphere and a rotated cuboid.

The full-wave sphere series is exact for a smooth sphere. The box control
is only its derivative at zero contrast, multiplied by that contrast.
"""
from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter, process_time
from unittest.mock import patch
import sys

import numpy as np
from scipy.spatial.transform import Rotation

from fullwave import solve,regions
from fullwave.files import frame
from orchestration.checks.full_wave import bodies
from .tensor_cases import directions,compare
from .tensor_reference import Profile,pattern,coefficients,CENTER,R
from .metrics import report

MATERIALS = dict(dielectric=(1.,0.),lossy=(1.-.17j,.18-.08j),magnetic=(.12-.02j,.99-.05j),
                 matched=(1.-.01j,.946-.01j),negative=(-.75-.22j,.13-.01j))
GEOMETRY = ('ball','rings','box','joined','pair')
AXES = Rotation.from_euler('ZYX',[19.,-26.,31.],degrees=True).as_matrix()
LENGTHS = R*np.array([2.1,1.45,1.])
OTHER = (-.43-.15j,.28-.03j)


def cut(mono):
    az,el,tx = directions(mono)
    return np.repeat(az,len(el)),np.tile(el,len(az)),tx


def reference(kind,ka,e,m,mono):
    a,b,tx = cut(mono)
    k = ka/R
    if kind in ('box','joined','pair'):
        # First variation of the exact volume equation. A uniform polarization
        # over a box has a separable Cartesian Fourier transform.
        rx,q = frame(a,b)
        send,p = frame(*tx) if tx is not None else (rx,q)
        s = k*(rx+send)
        h,t = np.cross(p,send[:,None,:]),np.cross(q,rx[:,None,:])
        def field(e,m,lengths,dx):
            v = np.sinc((s@AXES)*lengths/(2*np.pi)).prod(axis=1)*np.prod(lengths)
            v = v*np.exp(1j*(s@(CENTER+dx*AXES[:,0])))
            g = e*(q@p.transpose(0,2,1))-m*(t@h.transpose(0,2,1))
            return (k*k/(4*np.pi))*v[:,None]*g[:,[0,1,0,1],[0,1,1,0]]
        if kind=='box':
            return field(e,m,LENGTHS,0.)
        dx = .05 if kind=='joined' else .078
        lengths = np.full(3,.1)
        return field(e[0],m[0],lengths,-dx)+field(e[1],m[1],lengths,dx)
    law = Profile((1.+e,0.,0.),(1.+m,0.,0.))
    coeff = coefficients(law,ka,degree=26,analytic=True)
    return pattern(coeff,k,a,b,tx)


def geometry(kind,n=3):
    if kind=='ball':
        return bodies.ball_mesh(R,n)+CENTER
    if kind=='rings':
        t = np.linspace(0.,np.pi,65)
        r = R*np.sin(t)
        r[[0,-1]]=0.
        return bodies.turned(list(zip(r,R*np.cos(t))),sides=72)+CENTER
    if kind in ('joined','pair'):
        from .test_regions import divided_box
        if kind=='joined':
            t,ids,_ = divided_box()
        else:
            one = bodies.box([-.05]*3,[.05]*3)
            t = np.concatenate([one-[.078,0,0],one+[.078,0,0]])
            ids = np.repeat([0,1],len(one))
        names = ('left','right','cut')[:int(ids.max())+1]
        return t@AXES.T+CENTER,ids,names
    return bodies.box(-LENGTHS*.5,LENGTHS*.5)@AXES.T+CENTER


def setup(kind,ka,material,scale,mono):
    e,m = np.array(MATERIALS[material])*scale
    ghz = ka*bodies.C0/(2*np.pi*R*1.e9)
    def law(e,m):
        return dict(eps=[1.+float(e.real),float(e.imag)],mu=[1.+float(m.real),float(m.imag)])
    obj = geometry(kind)
    if kind in ('joined','pair'):
        from .test_regions import divided_box
        u,v = np.array(OTHER)*scale
        props = dict(blocks=dict(zip(obj[2],divided_box()[2])),
                     materials={'left':law(e,m),'right':law(u,v)})
        e,m = (e,u),(m,v)
    else:
        props = dict(blocks={'*':dict(minus='body',plus='air')},materials={'body':law(e,m)})
    truth = reference(kind,ka,e,m,mono)
    az,el,tx = directions(mono)
    kwargs = dict(mesh=obj,frequencies=[ghz],azimuths=az,elevations=el,transmitter=tx,
                  **props,progress=None)
    return kwargs,truth


def run(kind,ka,material,scale,mono,method,minimum,threads,quality):
    args,truth = setup(kind,ka,material,scale,mono)
    tag = f"{kind}-{ka:g}-{material}-{scale:g}-{'mono' if mono else 'bi'}-{method}-{minimum}-{quality}"
    print(tag,file=sys.stderr,flush=True)
    Path('scratch').mkdir(exist_ok=True)
    path = Path('scratch')/f'contrast-{tag}.npz'
    opts = dict(threads=threads,quality=quality,angular_interpolation=False,minimum=minimum)
    if method.startswith('volume'):
        opts['volume_cells'] = int(method[6:])
    if method in ('raw','subtract'):
        # Raw and subtraction both retain a full-precision, identical exterior.
        opts.update(precision='double',compress_rhs=False,air_reference=False)
    base = dict(kind=kind,ka=ka,material=material,scale=scale,mono=mono,method=method,
                ghz=args['frequencies'][0],options=opts,save=str(path))
    original = regions.transmission_system
    def transparent(mesh,symmetry,k,pairs,media,*a,**kw):
        media = {key:(1.+0j,1.+0j) for key in media}
        return original(mesh,symmetry,k,pairs,media,*a,**kw)
    tic,cpu = perf_counter(),process_time()
    try:
        result = solve(**args,options=opts)
        detail, = result.diagnostics
        x = result.field[:,:,0].reshape(-1,4)
        if method=='subtract':
            with patch.object(regions,'transmission_system',transparent):
                vacuum = solve(**args,options=opts)
            a, = vacuum.diagnostics
            assert a['dof']==detail['dof'] and a['target_m']==detail['target_m']
            y = vacuum.field[:,:,0].reshape(-1,4)
            base.update(vacuum=a,removed_m=float(abs(y).max()))
            x = x-y
    except ValueError as exc:
        return report('refused',tic,**base,reason=str(exc))
    elapsed,ticks = perf_counter()-tic,process_time()-cpu
    np.savez(path,value=x,truth=truth)
    report('contrast',tic,**base,wall_s=elapsed,cpu_s=ticks,details=detail,
           **compare(x,truth,mono))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=GEOMETRY)
    p.add_argument('method',choices=['raw','subtract','public','volume12','volume20','volume32','volume48'])
    p.add_argument('--ka',type=float,default=1.4)
    p.add_argument('--material',choices=MATERIALS,default='lossy')
    p.add_argument('--scale',type=float,default=1.e-4)
    p.add_argument('--mono',action='store_true')
    p.add_argument('--minimum',type=int)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--quality',choices=['survey','standard','fine'],default='standard')
    run(**vars(p.parse_args()))
