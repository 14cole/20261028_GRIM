"""Finned impedance targets with an independent meridian solution.

Run one code per process, retaining all channels. Use the comparison
implementation only through its documented System interface.
"""
from __future__ import annotations

from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time

import numpy as np
from fullwave import solve
from fullwave.files import frame
from fullwave.materials import ETA0
from orchestration.checks.full_wave import bodies

from .baseline import load,REV
from .rim_cases import profile,SIDES,THETA,HOLD,TRIALS,path
from .ghost_compare import reference,misses
from .metrics import score,report
from .coated_suite import model


METHODS = {'standard':{},'circular':dict(smooth_rings=True),
           'general':dict(algorithm='dense',fin_refine=False),
           'graded':dict(algorithm='dense',fin_refine=True),
           'fine':dict(algorithm='dense',fin_refine=True,quality='fine'),
           'cyclic-fine':dict(quality='fine')}
TARGETS = {name: (name,'pec',g,36) for name,g in {**TRIALS,**HOLD}.items()}
TARGETS.update({'disk-loaded':('fin','loaded',1.7,30),
                'spool-loaded':('spool','loaded',1.6,30),
                'skirt-loaded':('skirt','loaded',1.3,30),
                'disk-inductive':('fin','inductive',1.45,36),
                'disk-capacitive':('fin','capacitive',1.1,36),
                'washer-inductive':('washer','inductive',1.5,30)})


def cache(key,method):
    if method=='reference' and TARGETS[key][1]=='pec':
        return path(key,method)
    return Path('scratch')/f'compete-{key}-{method}.npz'


def experiment(key,method,plan=False):
    name,kind,g,panels = TARGETS[key]
    pts = profile(name)
    props = {} if kind=='pec' else model(kind)
    z = None if not props else complex(*props['blocks']['*']['impedance'])
    t = bodies.turned(pts,SIDES)[:,:,[0,2,1]]*[1.,-1.,1.]
    el = 90.-THETA
    directions = frame(np.zeros(len(el)),el)[0]
    output = cache(key,method)
    settings = dict(key=key,name=name,ghz=g,kind=kind,method=method,panels=panels,
                    sides=SIDES,model=props,save=str(output))
    if method=='external':
        from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
        api = load()
        settings.update(rev=REV)
    if method!='reference' and not plan:
        with np.load(cache(key,'reference'),allow_pickle=False) as f:
            truth = f['field']
            np.testing.assert_array_equal(THETA,f['theta'])
    start,cpu = perf_counter(),process_time()
    try:
        if method=='reference':
            geom = ([(2,int(z is not None),0,0,pts)],{},{1:z} if z is not None else {})
            a = reference(key,g,THETA,panels//2,geometry=geom)
            middle = perf_counter()
            truth = reference(key,g,THETA,panels,geometry=geom)
            dt = perf_counter()-middle
            settings.update(fine_s=dt)
            field = a
        elif method=='external':
            shape = MeshShape(t)
            skin = api.skin_of(shape)
            loaded = float(z is not None)
            ratio = float(api.finer_for(np.array([[z/ETA0]]) if loaded else None,1)[0])
            side = api.Size.of(shape,loaded).side(g,ratio)
            mesh = api.even(skin,side)
            if loaded and np.any(mesh.coat!=1):
                raise ValueError('Comparator lost skin labels')
            a = api.System(mesh,g,threads=4,impedance=[0.,z/ETA0] if loaded else None)
            needed = api._bytes(a.size,len(el))/2**30
            settings.update(dof=int(a.size),estimated_GiB=float(needed),edge_m=float(side))
            if plan:
                return report('plan',start,**settings)
            if needed>11.:
                raise ValueError('Comparator preflight above 11 GiB test cap')
            a.fill()
            a.factor()
            field = a.fields(directions)
        else:
            opt = dict(threads=4,**METHODS[method])
            settings.update(options=opt)
            out = solve(t,[g],[0.],el,options=opt,plan=plan,**props)
            if plan:
                return report('plan',start,**settings,details=out[0])
            field = out.field[0,:,0,:]
            settings.update(dof=out.diagnostics[0]['dof'],details=out.diagnostics[0])
    except (ValueError,ArithmeticError) as exc:
        return report('refused',start,**settings,reason=str(exc))
    wall,ticks = perf_counter()-start,process_time()-cpu
    delta = score(field[:,:2],truth)
    ij = np.unravel_index(delta['index'],truth.shape)
    if method=='reference':
        np.savez(output,theta=THETA,field=truth,coarse=field)
    else:
        np.savez(output,theta=THETA,field=field)
    report('compete',start,**settings,**delta,wall_s=wall,cpu_s=ticks,
           leakage_m=float(abs(field[:,2:]).max(initial=0.)),
           worst_theta=float(THETA[ij[0]]),channel=('VV','HH')[ij[1]],
           misses=misses(field[:,:2],truth,THETA))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('key',choices=TARGETS)
    p.add_argument('method',choices=['reference','external',*METHODS])
    p.add_argument('--plan',action='store_true')
    Path('scratch').mkdir(exist_ok=True)
    experiment(**vars(p.parse_args()))
