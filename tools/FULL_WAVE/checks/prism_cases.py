"""Fixed discrete interfaces for a physical metal-backed shell."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np

from fullwave.materials import C0
from fullwave.topology import index,signed_volume
from orchestration.checks.full_wave.bodies import ball_mesh,turned
from . import prisms
from .metrics import report,score
from .sweeps import exact


LAYER = (2.72-.08j,1.15-.02j)
SPHERES = {
    'dip':(.75,[(.11,2.8-.04j,1.1)]),
    'thin':(1.5,[(.102,*LAYER)]),
    'strong':(1.1,[(.109,5.6-.04j,1.5-.02j)]),
    'double':(.9,[(.104,*LAYER),(.107,1.95-.09j,1.)])
}


def sphere(name,level,fit):
    g,layers = SPHERES[name]
    m = index(ball_mesh(1.,level))
    if fit:
        m.points *= (4.*np.pi/(3.*signed_volume(m.triangles)))**(1./3.)
    xyz = np.array([r*m.points for r in [.1]+[v[0] for v in layers]])
    az = np.r_[1.,14.,np.arange(0.,360.,10.)+3.]
    el = np.r_[0.,75.,np.linspace(-87.,87.,36)]
    y = np.full((len(az),2),exact.sphere(.1,layers,g))
    return g,xyz,m.faces,[pair[1:] for pair in layers],az,el,y


def cylinder(level,fit):
    """Same two outlines as checks.ghost_compare.layer."""
    count = 12+8*(level-1)
    side = 4*level
    cap = level+1
    top = [(r,1.) for r in np.linspace(0.,1.,cap+1)]
    wall = [(1.,z) for z in np.linspace(1.,-1.,side+1)[1:]]
    bottom = [(r,-1.) for r in np.linspace(1.,0.,cap+1)[1:]]
    t = turned(top+wall+bottom,count)[:,:,[0,2,1]]*[1.,-1.,1.]
    m = index(t)
    if fit:
        step = 2.*np.pi/count
        m.points[:,:2] *= np.sqrt(step/np.sin(step))
    x = m.points
    xyz = np.array([x*[.055,.055,.09],x*[.06,.06,.095]])
    with np.load(Path('scratch')/'ghost-layer-1.2-2.5-32.npz',allow_pickle=False) as f:
        theta,truth = f['theta'],f['truth']
    return 1.2,xyz,m.faces,[(2.7-.042j,1.17-.023j)],np.zeros_like(theta),90.-theta,truth


def build(name,level,subdivisions,fit):
    source = cylinder(level,fit) if name=='can' else sphere(name,level,fit)
    g,x,f,media,az,el,y = source
    paths = [np.linspace(a,b,subdivisions,endpoint=False) for a,b in zip(x,x[1:])]
    dom = prisms.shell(np.concatenate(paths+[x[-1:]]),f)
    media = [pair for pair in media for _ in range(subdivisions)]
    return dom,media,g,az,el,y


def run(name,level,method,subdivisions,fit,threads):
    if method=='surfaces' and subdivisions!=1:
        raise ValueError('No artificial interfaces for the transmission formulation')
    dom,media,ghz,az,el,y = build(name,level,subdivisions,fit)
    k = 2.*np.pi*ghz*1.e9/C0
    args = dict(name=name,level=level,method=method,depth=subdivisions,fit=fit,ghz=ghz,
                faces=len(dom.boundary.faces),edges=dom.m,layers=dom.layers)
    tic = perf_counter()
    try:
        fn = prisms.solve if method=='prism' else prisms.surfaces
        x,details = fn(dom,k,media,az,el,threads=threads)
    except ValueError as exc:
        return report('refused',tic,**args,reason=str(exc))
    elapsed = perf_counter()-tic
    report('physical shell',tic,**args,elapsed=elapsed,details=details,az=az.tolist(),el=el.tolist(),
           values=np.ascontiguousarray(x).view(float).tolist(),control=y.view(float).tolist(),
           cross_m=float(abs(x[:,2:]).max()),**score(x[:,:2],y))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=[*SPHERES,'can'])
    p.add_argument('level',type=int,choices=[1,2,3])
    p.add_argument('method',choices=['prism','surfaces'])
    p.add_argument('--subdivisions',type=int,default=1,choices=[1,2,4])
    p.add_argument('--fit',action='store_true')
    p.add_argument('--threads',type=int,default=4)
    run(**vars(p.parse_args()))
