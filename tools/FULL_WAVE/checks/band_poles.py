"""A priori frequency panels on smooth and resonant exact sphere spectra.

Keep the full requested grid, including the samples that would have been
interpolated. Deliberately suppress geometry and solver alarms in this probe.
"""
from __future__ import annotations
import argparse
from time import perf_counter
import numpy as np

from fullwave.frequency import nodes,checked
from fullwave.materials import ETA0,C0
from .equations import radial,det
from .metrics import score,report


MEDIA = {'opaque':(100.+15j,), 'hard':(1.+320j,), 'pole':(.005+310j,),
         'resin':(2.96-.0963j,1.),'magnetic':(2.1-.031j,1.2-.01j),
         'absorber':(17.-.353j,3.33-1.72j),'glass':(4.-.0008j,1.),
         'lossless':(7.,1.), 'dense':(12.-.002j,1.), 'moderate':(6.-.3j,1.)}


def sphere(x,law):
    """Dimensionless backscatter. More terms than the shortest-wavelength cutoff."""
    n = np.arange(1,37)[:,None]
    total = np.zeros_like(x,complex)
    a,b = radial(n,x)
    for kind,sign in [('tm',1.),('te',-1.)]:
        if len(law)==1:
            z = law[0]/ETA0
            if kind=='tm':
                f = (a[...,1]-1j*z*a[...,0])/(b[...,1]-1j*z*b[...,0])
            else:
                f = (a[...,0]+1j*z*a[...,1])/(b[...,0]+1j*z*b[...,1])
        else:
            c,_ = radial(n,x,*law,kind=kind)
            f = det(a,c)/det(b,c)
        total += sign*((-1.)**n*(n+.5)*f).sum(0)
    return 1j*total/x


def panel(x,truth,scale,loss,bound,tolerance,cancel=None):
    """Work in ka. An interval cannot exceed 2.4 in internal ka or bound times its loss scale."""
    f = x*(C0/(2.e9*np.pi))
    g = np.empty((1,1,len(x),4),complex)
    actual = truth[None,None,:,None]*np.array([1.,1.,0.,0.])
    flags = np.ones(len(x),bool)
    a = 0
    counts = dict(accepted=0,rejected=0,short=0)
    held = 0.
    while a<len(x):
        end = min(x[a]+2.4/scale,x[a]*(1.+bound*loss) if bound else np.inf)
        b = min(len(x),a+512,int(np.searchsorted(x,end,side='right')))
        band = np.arange(a,b)
        layout = nodes(f[band])
        if layout is not None:
            t,h,z = layout[:3]
            known = band[np.r_[t,h]]
            g[:,:,known] = actual[:,:,known]
            q = checked(g,band,f,np.zeros(1),layout,tolerance,cancel)
            if q is not None and q['accepted']:
                flags[band[z]] = False
                counts['accepted'] += 1
                held = max(held,q['max_held_out_relative'])
            else:
                counts['rejected'] += 1
                g[:,:,band[z]] = actual[:,:,band[z]]
        else:
            counts['short'] += 1
            g[:,:,band] = actual[:,:,band]
        a = b
    values = g[0,0,:,0]
    np.testing.assert_array_equal(values[flags],truth[flags])
    s = score(values,truth)
    delta = abs(values-truth)/np.maximum(abs(truth),1.e-4*abs(truth).max())
    return dict(**s,**counts,omitted=int((~flags).sum()),worst_relative=float(delta.max()),
                max_accepted_hold=held,x_worst=float(x[delta.argmax()]))


def run(name,n,tolerance):
    law = MEDIA[name]
    start = perf_counter()
    if len(law)==1:
        scale = 1.
        z = law[0]/ETA0
        loss = 2*z.real/(1+abs(z)**2)
    else:
        scale = np.sqrt(abs(law[0]*law[1]))
        loss = sum(-p.imag/p.real for p in law)
    x = np.linspace(.8,11.2,n)
    truth = sphere(x,law)
    data = {}
    for key,mult,bound in [('base',1.,0.),('index',scale,0.),('loss4',scale,4.),
                           ('loss8',scale,8.),('loss16',scale,16.)]:
        t = perf_counter()
        d = panel(x,truth,mult,loss,bound,tolerance)
        data[key] = dict(check_s=perf_counter()-t,**d)
    report('panels',start,name=name,law=[[p.real,p.imag] for p in law],index_scale=scale,
           loss=loss,n=n,tolerance=tolerance,data=data)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('name',choices=MEDIA)
    p.add_argument('--n',type=int,default=4097)
    p.add_argument('--tolerance',type=float,default=.001)
    run(**vars(p.parse_args()))
