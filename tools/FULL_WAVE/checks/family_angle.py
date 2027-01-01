"""Revisit the supplied PEC tests with new GHOST directions and all four polarizations."""
from argparse import ArgumentParser
from time import perf_counter,process_time
import os
import subprocess
import sys
import numpy as np

from fullwave import solve
from .baseline import fixture
from .blind import co_rotate,transform
from .ghost_compare import reference
from .metrics import report
from .prism_sweeps import pack
from orchestration.checks.full_wave import bodies


FRAME = np.array([[1.,0.,0.],[0.,0.,1.],[0.,-1.,0.]])
OPTIONS = {
    'standard':{},
    'fine':dict(quality='fine'),
    'circular':dict(smooth_rings=True),
    'circular-fine':dict(smooth_rings=True,quality='fine'),
    'mirror':dict(mirror_rings=True),
    'paired':dict(mirror_rings=True,smooth_rings=True),
}


def meridian(name,ghz,az,el,count):
    r,t,q = co_rotate(az,el,FRAME)
    # Round only to merge duplicate directions. Do not interpolate over angle.
    theta,idx = np.unique(t.round(10),return_inverse=True)
    line = np.asarray(bodies.ROUND[name][0])
    y = reference(name,ghz,theta,count,geometry=([(2,0,0,0,line)],{},{}))
    return transform(r,q,y[idx.ravel()],np.zeros(3),ghz),len(theta)


def task(name,ghz,method):
    t,az,el,old = fixture(name,ghz)
    r = dict(name=name,ghz=ghz,method=method)
    assert np.array_equal(az,bodies.AZ) and np.array_equal(el,bodies.EL)
    a,i = np.unique(az,return_inverse=True)
    e,j = np.unique(el,return_inverse=True)
    if method=='20':
        from GRIM_Backend.po.calculation import round_body
        r.update(grim_panels=int(round_body._PER_WAVELENGTH))
    start,cpu = perf_counter(),process_time()
    try:
        if method.isdigit():
            y,count = meridian(name,ghz,az,el,int(method))
            r.update(incidences=count)
            if method=='20':
                r.update(supplied=pack(old))
        else:
            options = dict(threads=1,**OPTIONS[method])
            f = solve(t,[ghz],a,e,options=options,progress=None)
            r.update(options=options,details=f.diagnostics[0])
            y = f.field[i.ravel(),j.ravel(),0,:]
    except (ValueError,MemoryError,ArithmeticError,RuntimeError) as exc:
        return report('refused',start,reason=str(exc),**r)
    assert y.shape==(len(az),4) and np.isfinite(y).all()
    report('angles',start,**r,wall=perf_counter()-start,cpu_s=process_time()-cpu,fields=pack(y))


def series(methods,names):
    env = dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    for method in methods:
        for name in names:
            for ghz in bodies.ROUND[name][1]:
                subprocess.run([sys.executable,'-m','checks.family_angle',method,'--names',name,
                                '--ghz',str(ghz)],check=True,env=env)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('methods',nargs='+')
    p.add_argument('--names',choices=bodies.ROUND,nargs='+',default=list(bodies.ROUND))
    p.add_argument('--ghz',type=float)
    opt = p.parse_args()
    if opt.ghz is None:
        series(opt.methods,opt.names)
    else:
        task(opt.names[0],opt.ghz,opt.methods[0])
