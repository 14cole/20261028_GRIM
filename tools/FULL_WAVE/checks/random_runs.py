"""Seeded arbitrary hulls, random media and films versus independent integrals."""
from time import perf_counter
import argparse

import numpy as np
from scipy.spatial import ConvexHull

from fullwave.assembly import waves
from fullwave.boundary import surface_system
from fullwave.direct import solve_blocks
from fullwave.files import frame
from fullwave.materials import ETA0
from fullwave.regions import transmission_system
from fullwave.symmetry import Symmetry
from fullwave.topology import prepare_pec
from .dual_reference import fields
from .metrics import score,report


def sample(seed,kind,count=10,order=7,tolerance=None):
    rng = np.random.default_rng(seed)
    points = rng.normal(size=(count,3))
    points /= np.linalg.norm(points,axis=1)[:,None]
    points = points*rng.uniform(.03,.07,size=3)+rng.uniform(-.03,.04,size=3)
    mesh = prepare_pec(points[ConvexHull(points).simplices])
    eps = rng.uniform(1.2,5.)-1j*rng.uniform(.001,.6)
    mu = rng.uniform(.9,1.7)-1j*rng.uniform(0.,.2)
    z = rng.uniform(10.,250.)+1j*rng.uniform(-100.,200.)
    k = rng.uniform(.86,1.4)/max(np.linalg.norm(mesh.triangles-np.roll(mesh.triangles,1,1),axis=2).max(),.02)
    if kind=='solid':
        k /= max(1.,np.sqrt(abs(eps*mu)))
    r,pol = frame(rng.uniform(-180.,180.,9),rng.uniform(-85.,85.,9))
    args = dict(pec=dict(),cfie=dict(share=.03),opaque=dict(impedance=z),solid=dict(eps=eps,mu=mu))[kind]
    started = perf_counter()
    ref = fields(mesh.triangles,k,r,pol,order=order,**args)
    elapsed = perf_counter()-started
    sym = Symmetry(np.zeros(3))
    for fine in ((True,) if tolerance else (False,True)):
        now = perf_counter()
        if kind=='solid':
            op,a,m,p = transmission_system(mesh,sym,k,[('in','air')],{'air':(1.,1.),'in':(eps,mu)},fine,None)
        else:
            op,a,m,p = surface_system(mesh,sym,k,kind,np.array([z/ETA0 if kind=='opaque' else 0.]),
                                      args.get('share',0.),fine)
        ops = getattr(op,'ops',[op])
        if tolerance:
            for piece in ops:
                piece.control_near(tolerance)
        b,w = waves(mesh,a,k,r,pol,share=op.share,magnetic=m,threads=1)
        out = solve_blocks(op,p,b,w,threads=1)
        scores = score(out,ref)
        report('random',now,kind=kind,seed=seed,points=count,dof=op.size,k=k,order=order,
               parameters={tag:str(value) for tag,value in args.items()},native_threads=1,
               reference_seconds=elapsed,fine=fine,near=[p.near_report() for p in ops] if tolerance else None,**scores)
    return scores


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--seeds',type=int,nargs='+',default=[913,171,3802])
    p.add_argument('--count',type=int,default=10)
    p.add_argument('--order',type=int,default=7)
    p.add_argument('--tolerance',type=float)
    p.add_argument('--kinds',nargs='+',default=['pec','cfie','opaque','solid'])
    args = p.parse_args()
    for seed in args.seeds:
        for kind in args.kinds:
            sample(seed,kind,args.count,args.order,args.tolerance)
