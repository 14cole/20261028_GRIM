"""Same physical mesh, vary only the cell constitutive law next to the conductor."""
from argparse import ArgumentParser
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np
from fullwave import hybrid,volume,Options
from fullwave.materials import C0
from fullwave.files import frame
from fullwave.native import project
from fullwave.topology import normals
from fullwave.regions import prepare_regions,sides
from .metrics import report,score
from .hybrid_runs import model


def slab(chi,v,normal):
    # Static field in a Cartesian slab of dimensions 1 x 1 x v, on
    # its symmetry axis and at its center. Subtract the cell's own
    # depolarization to avoid counting it twice.
    n = 2/np.pi*np.arctan2(1.,v*np.sqrt(2.+v*v))
    t = (1.-n)/2.
    nn = normal[:,:,None]*normal[:,None]
    correction = ((n-t)[:,None,None]*nn+(t-v/3)[:,None,None]*np.eye(3))/v[:,None,None]
    return np.linalg.solve(np.eye(3)+chi@correction[:,None],chi)


def trial(cells,minimum,ghz,case,levels,looks):
    tic,cpu = perf_counter(),process_time()
    az = 12.+np.arange(looks)*180./looks
    opts = Options(threads=1,minimum=minimum,volume_cells=cells)
    (t,b,names),specs,media,ref,law = model(case,ghz,levels,az,24.)
    specs = [specs[v] for v in names]
    mesh,junction = prepare_regions(t,b,specs)
    pairs = sides(specs)
    k = 2*np.pi*ghz*1.e9/C0
    skin = hybrid.skin(mesh,pairs,k,opts,None)
    low,high = mesh.points.min(0),mesh.points.max(0)
    d = mesh.size/cells
    shape = (cells,)*3
    inputs = mesh,pairs,media,ghz,'.',shape,d,low,4,None
    with patch.object(volume,'_cut_contrast',lambda chi,v,normal:chi):
        active,p,external = volume._grid(*inputs)
    with patch.object(volume,'_exterior',lambda *args:None):
        _,_,ordinary = volume._grid(*inputs)
    v = volume._exterior(mesh,pairs,np.zeros(shape),shape,low,d,4,None)[tuple(active.T)]
    v = np.maximum(v,1.e-6)
    normal = normals(t)[project(t,p)[1]]
    alternative = slab(external,v,normal)
    r,pol = frame(az,np.full_like(az,24.))
    info = dict(alerts=[],notes=[])
    link = hybrid.Coupled(skin,p,d,external.shape[1]*3,opts,info,None)
    conv = volume.Convolution(shape,k*d,active,external.shape[1]==2)
    shared = dict(ghz=ghz,name=case,levels=levels,minimum=minimum,cells=cells,directions=looks,
                  surface=link.n,volume=external.size//3,setup_s=perf_counter()-tic,
                  setup_cpu_s=process_time()-cpu)
    for label,chi in [('laminate',ordinary),('exterior',external),('slab',alternative)]:
        link.detail.update(boundary_residual=0.,held_max=0.,stationary_residual=0.)
        start,proc = perf_counter(),process_time()
        try:
            value,it,res = volume._fields(p,chi,k*d,d,conv,r,pol,None,2.e-7,None,conductor=link)
        except ValueError as ex:
            report('refused',start,**shared,law=label,reason=str(ex))
            continue
        report('cell_model',start,**shared,law=label,max_iterations=it,residual=res,
               cpu_s=process_time()-proc,details=link.detail,**score(value[:,:2],ref))


if __name__=='__main__':
    a = ArgumentParser()
    a.add_argument('--cells',type=int,default=10)
    a.add_argument('--minimum',type=int,default=280)
    a.add_argument('--ghz',type=float,default=.57)
    a.add_argument('--levels',type=int,default=3)
    a.add_argument('--case',choices=['dielectric','magnetic'],default='dielectric')
    a.add_argument('--looks',type=int,default=1)
    trial(**vars(a.parse_args()))
