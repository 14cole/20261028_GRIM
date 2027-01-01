"""Quadrature cost and error for uniform polarization on a closed skin."""
from argparse import ArgumentParser
import ctypes as ct
from functools import lru_cache
from pathlib import Path
from time import perf_counter,process_time

import numpy as np
from scipy.integrate import quad

from fullwave.assembly import _parallel,_Rule,quadrature
from fullwave.native import I,P
from fullwave.topology import signed_volume,check
from orchestration.checks.full_wave.bodies import box
from .ellipsoid import job,KA,rotate,properties,depolarization,report


HERE = Path(__file__).resolve().parents[1]
SAMPLES = ['cube','brick','fin','foil','round','slant','long','blade','tilted','ferrite']
PRISMS = {
    'cube':(1.,1.,1.),
    'brick':(1.,.68,.34),
    'fin':(1.,.63,.035),
    'foil':(1.,.9,.003),
}
LEVELS = [4,6,9,14]


@lru_cache(None)
def lib():
    result = ct.CDLL(str(HERE/'scratch'/'depolarization.so'))
    result.mean_faces.argtypes = [I,P,P,P]
    result.mean_faces.restype = I
    result.mean_charge.argtypes = [I,I,I,P,P,I,P,P]
    result.mean_charge.restype = I
    return result


def accelerated(t,level=1,threads=1,cancel=None,high=False):
    """Apply the scalar static integral to three uniform surface charges."""
    if high:
        level = 3
    check(cancel)
    center = .5*(t.max(axis=(0,1))+t.min(axis=(0,1)))
    size = np.ptp(t.reshape(-1,3),axis=0).max()
    t = np.ascontiguousarray((t-center)/size,dtype=float)
    v = signed_volume(t)
    assert v>0.
    n = len(t)
    native = lib()
    weights = [quadrature(q) for q in ('three','six','twelve',LEVELS[level])]
    rules = (_Rule*4)(*[_Rule(len(w),w.ctypes.data) for w in weights])
    data = np.empty((n,native.mean_faces(0,None,None,None)),np.uint8)
    rc = native.mean_faces(n,t.ctypes.data,data.ctypes.data,rules)
    if rc:
        raise ValueError("Degenerate patch in static integration")
    partial = np.empty((n,3,3))
    stop = I(0)
    workers = min(n,threads)
    def group(begin,end):
        for i in range(begin,end):
            rc = native.mean_charge(i,workers,n,data.ctypes.data,rules,level,
                                    ct.byref(stop),partial.ctypes.data)
            if rc:
                raise InterruptedError('Static surface integration canceled')
    _parallel(workers,workers,group,stop,cancel,interruptible=True)
    total = partial.sum(0)
    return .5*(total+total.T)/(4*np.pi*v)


def prism(lengths):
    """Face-pair reduction for a box in principal coordinates."""
    def side(a,b,c):
        def val(x,y):
            r = np.hypot(x,y)
            return c*np.arcsinh(c/r)-c*c/(np.hypot(c,r)+r)
        def integrand(t):
            y = b*t*t
            return 2.*b*t*(b-y)*(val(0.,y)-val(a,y))
        energy = quad(integrand,0.,1.,epsabs=1.e-15,epsrel=1.e-12,limit=200)[0]
        return 2.*energy/(np.pi*a*b*c)
    d = np.array([side(*np.roll(lengths,-j)) for j in range(3)])
    np.testing.assert_allclose(d.sum(),1.,atol=1.e-11,rtol=0.)
    return d


def input_case(name,subdivision=3):
    if name in PRISMS:
        sizes = PRISMS[name]
        d = prism(sizes)
        q = rotate((23.,-47.,18.))
        t = box(np.zeros(3),sizes)@q.T
        for _ in range(subdivision):
            t = refine(t)
    else:
        ratio,q,_,_ = properties(name)
        d,_ = depolarization(ratio)
        t = job(name,16,KA,subdivision,False)['mesh']
    return (t[:,::-1] if signed_volume(t)<0 else t),q@np.diag(d)@q.T


def refine(t):
    a,b,c = np.moveaxis(t,1,0)
    u,v,w = .5*(a+b),.5*(b+c),.5*(c+a)
    return np.array([[a,u,w],[b,v,u],[c,w,v],[u,v,w]]).transpose(0,2,1,3).reshape(-1,3,3)


TRIALS = [(name,sub) for name in PRISMS for sub in (0,2)]
TRIALS += [(name,3) for name in SAMPLES if name not in PRISMS]


def run(index,levels,threads):
    name,sub = TRIALS[index]
    t,y = input_case(name,sub)
    for level in levels:
        start,tick = perf_counter(),process_time()
        x = accelerated(t,level,threads)
        wall,cpu = perf_counter()-start,process_time()-tick
        report('static_charge',start,index=index,kind=name,sub=sub,faces=len(t),level=level,
               wall=wall,cpu_s=cpu,target=y.tolist(),raw=x.tolist(),trace=float(x.trace()),
               absolute=float(abs(x-y).max()),normalized=float(abs(x/x.trace()-y).max()))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('index',type=int,choices=range(len(TRIALS)))
    p.add_argument('--levels',type=int,nargs='+',choices=range(len(LEVELS)),default=[0,1,2,3])
    p.add_argument('--threads',type=int,default=1)
    run(**vars(p.parse_args()))
