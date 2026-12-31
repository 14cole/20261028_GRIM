"""Contact of an annular sheet with a closed conducting drum.

GHOST supports a sheet joined to a PEC and a resolved metal flange on
an impedance surface. Use the two families as independent limits.
"""
from argparse import ArgumentParser
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from fullwave import solve
from orchestration.checks.full_wave import bodies
from .ghost_compare import reference,misses
from .metrics import report,score

CASES = {
    'short':(0j,0j),
    'sheet':(0j,85+15j),
    'loaded':(70+35j,0j),
    'both':(70+35j,85+15j)
}


def geometry(test,width):
    body,sheet = CASES[test]
    r,a,h = .045,.093,.055
    above = [(0.,h),(r,h),(r,width/2)]
    below = [(r,-width/2),(r,-h),(0.,-h)]
    fin = [(r,0.),(a,0.)] if not width else [(r,width/2),(a,width/2),(a,-width/2),(r,-width/2)]
    law = {}
    if body:
        law[1] = body
    if sheet:
        if width:
            raise ValueError('The sheet has no opaque equivalent')
        law[2] = sheet
    return [(2,int(bool(body)),0,0,above),(2,int(bool(body)),0,0,below),
            (1 if width==0. else 2,2 if sheet else 0,0,0,fin)],{},law


def model(test,width,sides):
    seg,_,laws = geometry(test,width)
    t,tags = [],[]
    info = {}
    for i,(kind,num,_,_,profile) in enumerate(seg):
        tt = bodies.turned(profile,sides)
        t.append(tt[:,:,[0,2,1]]*[1.,-1.,1.])
        tags += [i]*len(tt)
        spec = dict(minus='pec',plus='air')
        if kind==1:
            spec = dict(sheet=laws.get(num,0.))
        elif num:
            spec['impedance'] = laws[num]
        info[str(i)] = spec
    return (np.concatenate(t),np.array(tags),tuple(info)),info


def save_path(name,g,width):
    return Path('scratch')/f'flange-{name}-{g:g}-{width:g}.npz'


def run(name,ghz,step,panels,width,sides,prepare,options,tag,compare,bridge=False):
    theta = np.arange(0.,180.+1.e-8,step)
    cfg = dict(name=name,ghz=ghz,step=step,width=width)
    path = save_path(name,ghz,width)
    path.parent.mkdir(exist_ok=True,parents=True)
    if prepare:
        geom = geometry(name,width)
        t0 = perf_counter()
        try:
            prior = reference(name,ghz,theta,panels//2,geometry=geom)
            start = perf_counter()
            fine = reference(name,ghz,theta,panels,geometry=geom)
        except (ValueError,RuntimeError) as exc:
            return report('unavailable',t0,**cfg,reason=str(exc))
        report('ghost_flange',start,**cfg,panels=panels,misses=misses(prior,fine,theta),
               **score(prior,fine))
        np.savez(path,truth=fine,previous=prior,theta=theta)
        return
    mesh,blocks = model(name,width,sides)
    start = perf_counter()
    cfg.update(sides=sides,options=options,tag=tag,bridge=bridge)
    try:
        if bridge:
            from functools import partial
            from unittest.mock import patch
            from fullwave.boundary import skin_magnetic
            with patch('fullwave.boundary.skin_magnetic',partial(skin_magnetic,stop_on_pec=False)):
                result = solve(mesh,[ghz],[0.],90.-theta,blocks=blocks,options=options)
        else:
            result = solve(mesh,[ghz],[0.],90.-theta,blocks=blocks,options=options)
    except ValueError as exc:
        return report('refused',start,**cfg,reason=str(exc))
    field = result.field[0,:,0]
    scores = {}
    if compare is not None:
        target = Path('scratch')/compare
        with np.load(target) as saved:
            np.testing.assert_array_equal(theta,saved['theta'])
            truth = saved['truth']
        scores.update(comparison=compare,misses=misses(field[:,:2],truth,theta),
                      **score(field[:,:2],truth))
    report('flange',start,**cfg,details=result.diagnostics[0],
           leakage_m=float(abs(field[:,2:]).max()),**scores)
    np.savez(save_path(tag+'-'+name,ghz,width),truth=field[:,:2],theta=theta,full=field)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=list(CASES))
    p.add_argument('--ghz',type=float,default=1.2)
    p.add_argument('--step',type=float,default=2.5)
    p.add_argument('--panels',type=int,default=28)
    p.add_argument('--width',type=float,default=0.)
    p.add_argument('--sides',type=int,default=64)
    p.add_argument('--prepare',action='store_true')
    p.add_argument('--options',type=json.loads,default=dict(threads=1))
    p.add_argument('--tag',default='test')
    p.add_argument('--compare')
    p.add_argument('--bridge',action='store_true',help='Let M cross the shorted contact for comparison')
    run(**vars(p.parse_args()))
