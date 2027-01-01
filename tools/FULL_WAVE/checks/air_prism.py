"""Feed air into unchanged shell grids. Compare with the solid PEC meridian alone."""
from argparse import ArgumentParser
from contextlib import contextmanager
import hashlib
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import solve,prisms,regions
from .bevel_wave import geometry,surface
from .ghost_compare import reference
from .gradient_stack import use
from .metrics import report
from .prism_sweeps import pack


THETA = np.arange(181,dtype=float)
SLOPES = dict(point=.1,blunt=.4,wide=1.)
GHZ = 1.7


def shape(name):
    line = np.asarray(geometry('point')[0][0][-1])
    line[:,1] *= SLOPES[name]/SLOPES['point']
    return line


@contextmanager
def set_air(method,data):
    # Keep both meshes despite identical media. In normal operation the
    # geometry step would remove an air-air boundary.
    def record(mesh):
        a = np.ascontiguousarray(mesh.points[mesh.faces],dtype='<f8')
        data.update(signature=hashlib.sha256(a).hexdigest(),triangles=len(a))
    if method=='surface':
        old = regions.transmission_system
        def build(mesh,sym,k,pairs,media,*args,**kwargs):
            assert len(pairs)==2 and len(media)>=2 and 'outer' in media
            record(mesh)
            return old(mesh,sym,k,pairs,dict(media,outer=(1.+0j,1.+0j)),*args,**kwargs)
        with patch.object(regions,'transmission_system',build):
            yield
    else:
        old = prisms.load_system
        def load(mesh,sym,k,stack,pairs,media,*args,**kwargs):
            assert len(pairs)==2 and 'outer' in media
            record(mesh)
            return old(mesh,sym,k,stack,pairs,dict(media,outer=(1.+0j,1.+0j)),*args,**kwargs)
        with patch.object(prisms,'load_system',load),use(method):
            yield


def trial(name,method,n,quality,minimum,thickness):
    data = dict(name=name,method=method,n=n,quality=quality,minimum=minimum,
                thickness=thickness,ghz=GHZ)
    tic,cpu = perf_counter(),process_time()
    try:
        if method=='ghost':
            v = reference(name,GHZ,THETA,n,geometry=([(2,0,0,0,shape(name))],{},{}))
        else:
            obj,spec = surface('point',72,False)
            obj[:,:,2] *= SLOPES[name]/SLOPES['point']
            spec['blocks']['*']['layers'][0]['thickness_m'] = thickness
            opt = dict(quality=quality,minimum=minimum,threads=1,precision='double',miter_limit=12.,
                       angular_interpolation=False,algorithm='dense')
            if method=='bare':
                out = solve(obj,[GHZ],[0.],90.-THETA,options=opt,progress=None)
            else:
                if method!='surface':
                    opt.update(prism_intervals=n)
                with set_air(method,data):
                    out = solve(obj,[GHZ],[0.],90.-THETA,options=opt,progress=None,**spec)
                assert 'signature' in data
            v = out.field[0,:,0,:]
            data.update(options=opt,details=out.diagnostics[0])
    except (ArithmeticError,MemoryError,ValueError,RuntimeError) as e:
        return report('refused',tic,**data,reason=str(e))
    assert np.isfinite(v).all()
    report('air',tic,**data,wall=perf_counter()-tic,cpu_s=process_time()-cpu,fields=pack(v))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=SLOPES)
    p.add_argument('method',choices=['ghost','surface','bare','linear','gradient','quadratic','normal'])
    p.add_argument('n',type=int)
    p.add_argument('--quality',default='survey')
    p.add_argument('--minimum',type=int,default=1000)
    p.add_argument('--thickness',type=float,default=.002)
    trial(**vars(p.parse_args()))
