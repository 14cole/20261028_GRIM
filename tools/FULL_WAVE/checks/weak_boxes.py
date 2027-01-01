"""Test weak scattering where the spatial Fourier integral multiplies zero."""
from argparse import ArgumentParser
from contextlib import ExitStack
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import solve,volume
from .depolarization_probe import box,rotate,prism,accelerated
from .ellipsoid import CENTER,C0,directions,looks_of,compare,pack,report
from .mean_fast import correlate


BODIES = {
    'oblong': ((.18,.11,.052),(37.,12.,-51.),'eps'),
    'strip': ((.22,.107,.024),(-23.,64.,49.),'eps'),
    'bar': ((.172,.052,.033),(53.,-29.,82.),'mu'),
}
TRIALS = [(name,scale) for scale in (1.e-4,1.e-6,1.e-8) for name in BODIES]
MODES = ('base','tight','mean','both')
KD = 2.e-8


def law(scale):
    # Use exactly the contrast encoded in a complex double material.
    return complex(1.+scale,-.2*scale)


def problem(name,scale,n=18,bodies=BODIES):
    widths,angles,keyword = bodies[name]
    w = np.asarray(widths)
    u = rotate(angles)
    t = box(-w/2,w/2)@u.T+CENTER
    az,el,tx = directions(False)
    k = KD/np.linalg.norm(w)
    return dict(mesh=t,frequencies=[k*C0/(2.e9*np.pi)],azimuths=az,elevations=el,
                transmitter=tx,blocks={'*':dict(minus='body',plus='air')},
                materials={'body':{keyword:law(scale)}},progress=None,
                options=dict(threads=1,volume_cells=n))


def reference(name,scale,bodies=BODIES):
    widths,angles,keyword = bodies[name]
    w = np.asarray(widths)
    u = rotate(angles)
    k = KD/np.linalg.norm(w)
    delta = law(scale)-1
    y = u@np.diag(prism(w))@u.T
    az,el,tx = directions(False)
    r,v,h = looks_of(np.repeat(az,len(el)),np.tile(el,len(az)))
    s,a,b = looks_of(np.array([tx[0]]),np.array([tx[1]]))
    p,q = np.stack([a,b],axis=1),np.stack([v,h],axis=1)
    amplitude = k*k*w.prod()/(4*np.pi)
    if keyword=='mu':
        p,q = np.cross(p,s[:,None]),np.cross(q,r[:,None])
        amplitude = -amplitude
    p = p.transpose(0,2,1)
    phase = k*(r+s)
    spatial = np.prod(np.sinc((phase@u)*w/(2*np.pi)),axis=1)
    # Keep the full first variation in frequency and only the
    # zero-frequency part of the second variation after recentering.
    field = delta*(q@p)*spatial[:,None,None]-delta**2*(q@y@p)
    field *= amplitude*np.exp(1j*phase@CENTER)[:,None,None]
    v = 1.+.5*KD**2
    d = abs(delta)
    bound = abs(amplitude)*(d*d*(KD+.5*KD**2)+d**3*v*v/(1.-d*v))
    return field[:,[0,1,0,1],[0,1,1,0]],float(bound)


def trial(args,mode,scale,level=1):
    original = volume._material_fraction
    fields = volume._fields
    state = []
    extra = {}
    def trace(t,*a,**kw):
        f = original(t,*a,**kw)
        state.append((t,f))
        return f
    def modify(points,chi,kd,d,conv,r,pol,tx,tolerance,cancel,*a,**kw):
        if mode in ('mean','both'):
            t,f = state.pop()
            active = np.column_stack(conv.index)
            flat = np.ravel_multi_index(conv.index,f.shape)
            n,lost = volume._fraction_normals(f,flat,active,cancel)
            h = accelerated(t,level=level,cancel=cancel)
            b = correlate(f,n,active,cancel)
            extra.update(lost=lost,integral=h.tolist(),grid=b.tolist())
            update = (b-h/h.trace())/f[conv.index].sum()
            apply = conv.apply
            def corrected(u):
                out = apply(u)
                out += (u.sum(0).reshape(-1,3)@update).ravel()
                return out
            conv.apply = corrected
        if mode in ('tight','both'):
            tolerance = max(1.e-14,2.e-7*abs(law(scale)-1))
        extra['tolerance'] = tolerance
        return fields(points,chi,kd,d,conv,r,pol,tx,tolerance,cancel,*a,**kw)
    with ExitStack() as stack:
        if mode in ('mean','both'):
            stack.enter_context(patch.object(volume,'_material_fraction',trace))
        if mode in MODES:
            stack.enter_context(patch.object(volume,'_fields',modify))
        start,tick = perf_counter(),process_time()
        out = solve(**args)
        wall,cpu = perf_counter()-start,process_time()-tick
    return out,start,dict(wall=wall,cpu_s=cpu,**extra)


def run(index,mode,n):
    name,scale = TRIALS[index]
    args = problem(name,scale,n)
    y,bound = reference(name,scale)
    out,start,data = trial(args,mode,scale)
    x = out.field.reshape(-1,4)
    s = compare(x,y,False)
    s.pop('misses')
    report('weak_box',start,index=index,kind=name,scale=scale,n=n,method=mode,bound_m=bound,
           detail=out.diagnostics[0],values=pack(x),score=s,**data)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('index',type=int,choices=range(len(TRIALS)))
    p.add_argument('mode',choices=[*MODES,'all','solver'],default='all',nargs='?')
    p.add_argument('--n',type=int,default=18)
    a = p.parse_args()
    for s in MODES if a.mode=='all' else [a.mode]:
        run(a.index,s,a.n)
