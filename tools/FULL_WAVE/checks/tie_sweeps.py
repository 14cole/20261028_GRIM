"""How tied projections affect monostatic returns and reusable directions."""
from argparse import ArgumentParser
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import volume,solve
from .tensor_reference import C0,CENTER,R,PROFILES,Profile,material,pattern,coefficients
from .metrics import report
from .volume_cuts import job
from .grid_ties import adjust


CASES = (
    # property profile, grid, count, k0 a, elevation in degrees
    ('sphere',8,360,1.61,14.),
    ('sphere',10,144,1.48,14.),
    ('sphere',12,144,1.61,14.),
    ('radial',8,144,1.02,27.),
    ('radial',10,36,1.48,14.),
    ('mapped',8,72,.98,27.),
    ('sphere',18,24,1.48,14.),
)
MODES = ('plain','align','point','both')


def case(i):
    name,n,count,x,el = CASES[i]
    args = job(name if name!='radial' else 'sphere')
    args['options']['volume_cells'] = n
    args.update(azimuths=np.arange(count)*360./count,elevations=[el],
                frequencies=[x*C0/(2*np.pi*R*1.e9)])
    if name=='radial':
        profile = PROFILES[name]
        args['materials']['body'] = dict(eps=material(profile.eps,'none'),
                                         mu=material(profile.mu,'none'))
    return args


def truth(i):
    name,n,count,x,el = CASES[i]
    profile = dict(sphere=Profile((2.5-.1j,0.,0.),(1.,0.,0.)),
                   radial=PROFILES['radial'],mapped=PROFILES['constant'])[name]
    coeff = coefficients(profile,x,degree=24,analytic=name!='radial')
    return pattern(coeff,x/R,np.arange(count)*360./count,np.full(count,el))


def run(i,mode):
    args = case(i)
    meta = {}
    domain = volume._domain
    def modified(mesh,pairs,media,shape,d,lower,samples,cancel,info,*a):
        data = domain(mesh,pairs,media,shape,d,lower,samples,cancel,info,*a)
        if mode not in ('release','plain'):
            t = process_time()
            meta.update(adjust(data,mode,mesh,shape,d,lower,cancel))
            meta.update(extra_cpu=process_time()-t)
        return data
    with patch.object(volume,'_domain',modified):
        start,cpu = perf_counter(),process_time()
        x = solve(**args)
        wall,cpu_s = perf_counter()-start,process_time()-cpu
    v = x.field[:,0,0]
    assert v.shape==(CASES[i][2],4) and np.isfinite(v).all()
    report('tie_sweeps',start,test=i,mode=mode,meta=meta,details=x.diagnostics[0],
           values=np.stack((v.real,v.imag),axis=-1).tolist(),wall=wall,cpu_s=cpu_s)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('i',type=int,choices=range(len(CASES)))
    p.add_argument('mode',choices=MODES+('release',))
    run(**vars(p.parse_args()))
