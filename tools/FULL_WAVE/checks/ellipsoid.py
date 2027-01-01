"""Independent electrostatic and magnetostatic limit on triaxial ellipsoids."""
from argparse import ArgumentParser
from contextlib import ExitStack
from functools import partial
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np
from scipy.integrate import quad
from scipy.spatial.transform import Rotation
from scipy.special import elliprd

from fullwave import solve,volume
from . import interface_probe,section_probe
from .dual_series import R,CENTER,C0,ball_mesh,directions,report,pack,compare
from .tensor_reference import looks_of


# Principal dimensions are ratios to the longest semiaxis. E and M are
# given in their own principal axes unless a scalar appears.
STUDY = {
    'round': ((1.,1.,1.),(0.,0.,0.),2.25-.08j,1.18-.035j),
    'slant': ((1.,.79,.55),(17.,37.,-20.),2.25-.08j,1.18-.035j),
    'blade': ((1.,.66,.16),(-7.,49.,21.),4.9-.04j,1.),
    'tilted': ((1.,.81,.51),(27.,-16.,54.),(1.4-.02j,2.1-.06j,3.4-.12j),
               (1.8-.02j,1.25-.04j,1.02-.02j)),
    'long': ((1.,.35,.29),(-16.,36.,77.),(2.2-.08j,4.7-.03j,1.1-.04j),1.),
    'ferrite': ((1.,.91,.38),(53.,15.,-4.),1.,(1.6-.045j,2.33-.03j,4.02-.02j)),
}
RESERVED = {
    'skew': ((1.,.46,.25),(39.,-63.,13.),(1.02-.03j,4.25-.07j,1.1-.02j),
              (2.4-.012j,1.6-.02j,1.25-.03j)),
    'thin': ((1.,.86,.097),(-33.,-27.,61.),2.84-.03j,1.04-.01j),
    'pin': ((1.,.245,.172),(-69.,57.,44.),1.2-.02j,3.93-.1j),
}
KA = 2.e-8
PILOT = ['closest','gradient','area','moment']
MEDIA = STUDY|RESERVED


def rotate(v):
    return Rotation.from_euler('xyz',v,degrees=True).as_matrix()


def tensor(a,angles):
    if np.ndim(a)==0:
        return np.eye(3)*a
    u = rotate(angles)
    m = u@np.diag(a)@u.T
    return (m+m.T)*.5


def depolarization(ratio):
    # N_i = abc/2 integral_0^inf ds / ((s+a_i^2) sqrt(prod_j(s+a_j^2))).
    # Carlson R_D normalizes the same integral by 3/2.
    u = np.square(ratio)
    n = np.array([elliprd(u[i-2],u[i-1],u[i]) for i in range(3)])*np.prod(ratio)/3
    np.testing.assert_allclose(n.sum(),1.,atol=2.e-14,rtol=0.)
    def check(i):
        def f(t):
            s = 1./t**2-1.
            return np.prod(ratio)/((s+u[i])*np.sqrt((s+u).prod())*t**3)
        return quad(f,0.,1.,epsabs=2.e-14,epsrel=5.e-14)[0]
    error = float(abs(n-[check(i) for i in range(3)]).max())
    assert error<2.e-13
    return n,error


def properties(kind):
    ratio,axis,eps,mu = MEDIA[kind]
    return (np.array(ratio),rotate(axis),tensor(eps,(32.,-23.,17.)),
            tensor(mu,(-16.,31.,49.)))


def target(kind,ka=KA,mono=False):
    ratio,q,e,m = properties(kind)
    az,el,tx = directions(mono)
    n,err = depolarization(ratio)
    size = R**3*ratio.prod()
    tensor_n = q@np.diag(n)@q.T
    def alpha(a):
        delta = a-np.eye(3)
        p = np.linalg.solve(np.eye(3)+delta@tensor_n,delta)
        np.testing.assert_allclose(p,p.T,atol=5.e-14,rtol=0.)
        return p*(4*np.pi*size/3.)
    r,v,h = looks_of(np.repeat(az,len(el)),np.tile(el,len(az)))
    rx = np.stack([v,h],axis=1)
    send,src = r,rx
    if tx is not None:
        send,v,h = looks_of(np.array([tx[0]]),np.array([tx[1]]))
        src = np.stack([v,h],axis=1)
    k = ka/R
    e_field = rx@alpha(e)@src.transpose(0,2,1)
    h_field = np.cross(rx,r[:,None])@alpha(m)@np.cross(src,send[:,None]).transpose(0,2,1)
    f = (k*k/(4*np.pi))*(e_field-h_field)*np.exp(1j*k*((r+send)@CENTER))[:,None,None]
    return f[:,[0,1,0,1],[0,1,1,0]],dict(dep=n.tolist(),integral_error=err)


def job(kind,n,ka,subdivision,mono):
    ratio,q,e,m = properties(kind)
    az,el,tx = directions(mono)
    mesh = (ball_mesh(R,subdivision)*ratio)@q.T+CENTER
    block = {'*':dict(minus='body',plus='air')}
    if n<0:
        if any(np.ndim(a) for a in MEDIA[kind][2:]):
            raise ValueError('Surface comparator needs an isotropic body')
        law = dict(eps=e[0,0],mu=m[0,0])
        options = dict(threads=1,minimum=-n)
    else:
        law = dict(eps=dict(tensor=e.tolist()),mu=dict(tensor=m.tolist()))
        options = dict(threads=1,volume_cells=n) if n else dict(threads=1,volume_extrapolate=True)
    return dict(mesh=mesh,blocks=block,materials=dict(body=law),options=options,
                frequencies=[ka*C0/(R*2.e9*np.pi)],azimuths=az,elevations=el,
                transmitter=tx,progress=None)


def run(kind,n,method,ka,subdivision,mono):
    y,rep = target(kind,ka,mono)
    args = job(kind,n,ka,subdivision,mono)
    extra = dict(general=True)
    with ExitStack() as stack:
        if method!='solver':
            if n<=0:
                raise ValueError('Choose a positive grid size for the normal comparison')
            if method in section_probe.METHODS:
                stack.enter_context(patch.object(interface_probe,'proposal',section_probe.proposal))
            stack.enter_context(patch.object(volume,'_grid',
                partial(interface_probe.grid,volume._grid,extra,method)))
        start,tick = perf_counter(),process_time()
        out = solve(**args)
        wall,cpu = perf_counter()-start,process_time()-tick
    if n==0:
        a,b = out.comparison()
        extra.update(fine=pack(a.reshape(-1,4)),coarse=pack(b.reshape(-1,4)))
    x = out.field.reshape(-1,4)
    s = compare(x,y,mono)
    s.pop('misses')
    report('ellipsoid',start,kind=kind,n=n,ka=ka,method=method,mono=mono,subdivision=subdivision,
           **extra,**rep,wall=wall,cpu_s=cpu,detail=out.diagnostics[0],values=pack(x),score=s)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=list(MEDIA))
    p.add_argument('n',type=int)
    p.add_argument('method',choices=PILOT+['solver','all'],nargs='?',default='solver')
    p.add_argument('--ka',type=float,default=KA)
    p.add_argument('--subdivision',type=int,default=3)
    p.add_argument('--mono',action='store_true')
    kw = vars(p.parse_args())
    method = kw.pop('method')
    for trial in PILOT if method=='all' else [method]:
        run(method=trial,**kw)
