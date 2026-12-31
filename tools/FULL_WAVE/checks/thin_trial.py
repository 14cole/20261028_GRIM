"""Use inward normal queries to distinguish short walls from exterior gaps."""
from argparse import ArgumentParser
from types import SimpleNamespace
from time import perf_counter
from unittest.mock import patch

import numpy as np
from fullwave import solve
from fullwave.native import project
from fullwave.proximity import facing
from fullwave.symmetry import symmetric_mesh
from fullwave.topology import edge_index,norm,normals
from .baseline import fixture
from .metrics import score,report


def select(mesh,h,rule,limit,cancel):
    t = mesh.triangles
    n = normals(t)
    c = t.mean(1)
    x,match = facing(t[:,::-1],c,-n,h*limit,cancel)
    thickness = norm(x-c)
    thin = (match>=0)&(thickness>mesh.size*2.e-9)&((n*n[match]).sum(1)<-.80)
    chosen = np.flatnonzero(thin)
    thin[match[chosen]] = True
    area = .5*norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    info = dict(panels=int(thin.sum()),fraction=float(area[thin].sum()/sum(area)),
                minimum_m=float(thickness[chosen].min()) if len(chosen) else None)
    if rule=='faces':
        return t[thin],info
    e,order,off = edge_index(mesh.faces)
    i,j = order[off[:-1]]//3,order[off[1:]-1]//3
    ridge = (n[i]*n[j]).sum(1)<np.cos(np.deg2rad(24.))
    active = ridge&(thin[i]|thin[j])
    edges = e[active]
    info.update(lines=len(edges))
    return mesh.points[edges[:,[0,1,1]]],info


def variant(rule,ratio,spacing,limit,ghz,threads,tag,control,plan,algorithm):
    t,az,_,_ = fixture('rocket',ghz)
    details = {}
    def augmented(original,symmetry,h,*,clearance=None,**kwargs):
        elements,info = select(original,h,rule,limit,kwargs.get('cancel'))
        details.update(info)
        if len(elements):
            previous = clearance
            def sizes(p):
                q,_ = project(elements,p)
                target = ratio*h+.45*norm(p-q)
                return target if previous is None else np.minimum(target,previous.sizes_at(p))
            pins = np.empty((0,3)) if clearance is None else clearance.pins
            clearance = SimpleNamespace(pins=pins,sizes_at=sizes)
        return symmetric_mesh(original,symmetry,h,clearance=clearance,**kwargs)
    opts = dict(threads=threads,spacing=spacing,grading=.65,minimum=2600,algorithm=algorithm)
    cfg = dict(rule=rule,ratio=ratio,limit=limit,spacing=spacing,ghz=ghz,tag=tag,control=control,
               algorithm=algorithm)
    tic = perf_counter()
    with patch('fullwave.solver.symmetric_mesh',augmented):
        try:
            out = solve(t,[ghz],az,options=opts,plan=plan)
        except ValueError as exc:
            return report('refused',tic,**cfg,reason=str(exc))
    if plan:
        return report('plan',tic,**cfg,selection=details,details=out[0])
    field = out.field[:,0,0]
    truth = np.load(f'scratch/{control}-rocket-{ghz:g}.npy')
    path = f'scratch/thin-{tag}-rocket-{ghz:g}.npy'
    report('thin',tic,**cfg,selection=details,details=out.diagnostics[0],save=path,
           **score(field[:,:2],truth[:,:2]))
    np.save(path,field)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('tag')
    p.add_argument('rule',choices=('faces','rims'))
    p.add_argument('ratio',type=float)
    p.add_argument('--ghz',type=float,default=1.5)
    p.add_argument('--spacing',type=float,default=.175)
    p.add_argument('--limit',type=float,default=.92)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--control',default='edge-control')
    p.add_argument('--algorithm',default='auto')
    p.add_argument('--plan',action='store_true')
    variant(**vars(p.parse_args()))
