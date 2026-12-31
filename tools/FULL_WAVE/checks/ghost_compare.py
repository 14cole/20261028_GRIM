"""Independent meridian targets for GHOST and three-dimensional triangle tests.

Uses the supplied ghost_kit.snapshot interface. The polar angle is from
the positive z axis. Rotate the 3-D mesh from y to z and use elevation
90 minus that angle in GRIM's original V/H frame.
"""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

from fullwave import solve
from orchestration.checks.full_wave import bodies
from .metrics import report,score

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
KIT = HERE/'orchestration/cross_review/results/second_round/scripts'
FREQUENCIES = dict(duct=2.4,fin=1.7,layer=1.2,cap=1.2,partition=1.2,divided=1.2,
                   thin=1.4,opaque=1.4,inductive=1.4,capacitive=1.4)


def data(name):
    d = dict(a=(2.7-.042j,1.17-.023j),b=(3.2-.3j,1.3-.12j))
    ids = {}
    if name=='duct':
        wall = [(0.,-.146),(.052,-.146),(.052,.16),(.056,.16),(.056,-.16),(0.,-.16)]
        return [(2,0,0,0,wall)],{},ids
    if name in ('fin','thin'):
        rim = [(0.,.0025),(.096,.0025),(.096,-.0025),(0.,-.0025)]
        return ([(2,0,0,0,rim)],{},ids) if name=='fin' else ([(3,0,1,0,rim)],dict(a=d['a']),ids)
    r,z,depth = .055,.09,.005
    front = [(0.,z),(r,z)]
    side = [(r,z),(r,-z),(0.,-z)]
    full = front+side[1:]
    if name=='cap':
        outer = [(0.,z+depth),(r,z+depth),(r,z)]
        return [(4,0,1,0,front),(2,0,0,0,side),(3,0,1,0,outer)],dict(a=d['a']),ids
    if name=='layer':
        outer = [(0.,z+depth),(r+depth,z+depth),(r+depth,-z-depth),(0.,-z-depth)]
        return [(4,0,1,0,full),(3,0,1,0,outer)],dict(a=d['a']),ids
    if name=='partition':
        return [(3,0,1,0,front+[(r,0.)]),(3,0,2,0,[(r,0.)]+side[1:]),
                (5,0,1,2,[(0.,0.),(r,0.)])],d,ids
    if name=='divided':
        # GHOST's type 5 interface requires a coated PEC core. Retain
        # the pure transmission version separately for a volume check.
        a,b = .023,.055
        return [(3,0,1,0,front+[(r,0.)]),(3,0,2,0,[(r,0.)]+side[1:]),
                (4,0,1,0,[(0.,b),(a,b),(a,0.)]),
                (4,0,2,0,[(a,0.),(a,-b),(0.,-b)]),
                (5,0,1,2,[(a,0.),(r,0.)])],d,ids
    ids[1] = dict(opaque=70+35j,inductive=5+245j,capacitive=10-163j)[name]
    return [(2,1,0,0,full)],{},ids


def mesh(name,sides):
    segments,d,z = data(name)
    names = ['',*d]
    parts,block,specs = [],[],{}
    for k,(kind,sheet,one,two,profile) in enumerate(segments):
        t = bodies.turned(profile,sides)
        parts.append(t[:,:,[0,2,1]]*[1.,-1.,1.])
        block.extend([k]*len(t))
        minus = 'pec' if kind in (2,4) else names[one if kind==3 else two]
        plus = 'air' if kind in (2,3) else names[one]
        specs[str(k)] = dict(minus=minus,plus=plus)
        if sheet:
            specs[str(k)]['impedance'] = z[sheet]
    media = {key:dict(eps=e,mu=u) for key,(e,u) in d.items()}
    return (np.concatenate(parts),np.array(block),tuple(specs)),dict(blocks=specs,materials=media)


def reference(name,ghz,theta,panels,*,geometry=None):
    sys.path[:0] = [str(KIT),str(ROOT/'tools/GHOST'),str(ROOT)]
    from ghost_kit import snapshot
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.assembly.fields import bodies_from_bor_solver_result
    segments,d,z = data(name) if geometry is None else geometry
    dielectrics = '\n'.join(f'{i} {e.real} {e.imag} {u.real} {u.imag}'
                            for i,(e,u) in enumerate(d.values(),1))
    resistances = '\n'.join(f'{i} constant {v.real} {v.imag} {v.real} {v.imag}' for i,v in z.items())
    parts = [(f'{kind} -{panels} {skin} {i} {j}',np.asarray(profile),False)
             for kind,skin,i,j,profile in segments]
    drawing = snapshot(parts,impedances=resistances,dielectrics=dielectrics)
    out = solve_monostatic_rcs_bor(drawing,[ghz],theta.tolist(),geometry_units='meters',workers=1)
    channel = bodies_from_bor_solver_result(out)[ghz]
    if not np.allclose(channel['theta_deg'],theta):
        raise ValueError("Unexpected GHOST angle order")
    return np.stack([channel['amp_vv'],channel['amp_hh']],axis=1)


def misses(value,truth,theta):
    peak = np.max(abs(truth))
    err = 20*np.log10(np.maximum(abs(value),1.e-15*peak)/np.maximum(abs(truth),1.e-15*peak))
    return [dict(theta=float(theta[i]),channel=('VV','HH')[j],signed_dB=float(err[i,j]),
                 weak=bool(abs(truth[i,j])<.01*peak),delta_m=float(abs(value[i,j]-truth[i,j])))
            for i,j in np.argwhere(abs(err)>1.)]


def run(name,ghz,step,panels,options,sides,prepare,plan):
    ghz = ghz or FREQUENCIES[name]
    theta = np.arange(0.,180.+1.e-8,step)
    file = Path('scratch')/f'ghost-{name}-{ghz:g}-{step:g}-{panels}.npz'
    config = dict(name=name,ghz=ghz,step=step,panels=panels)
    if name=='partition' and not plan:
        return report('unavailable',perf_counter(),**config,reason="GHOST requires a PEC core for TYPE 5. "
                      "Compare divided or use the volume reference for partition")
    if prepare:
        previous = reference(name,ghz,theta,max(8,panels//2))
        start = perf_counter()
        truth = reference(name,ghz,theta,panels)
        report('ghost_ref',start,**config,workers=1,misses=misses(previous,truth,theta),
               **score(previous,truth))
        file.parent.mkdir(parents=True,exist_ok=True)
        np.savez(file,truth=truth,theta=theta,previous=previous)
        return
    obj,model = mesh(name,sides)
    start = perf_counter()
    try:
        out = solve(obj,[ghz],[0.],90.-theta,**model,options=options,plan=plan)
    except ValueError as exc:
        report('refused',start,**config,options=options,sides=sides,reason=str(exc))
        return
    if plan:
        report('plan',start,**config,options=options,sides=sides,details=out[0])
        return
    with np.load(file) as data:
        np.testing.assert_array_equal(data['theta'],theta)
        field = out.field[0,:,0,:2]
        scores = score(field,data['truth'])
        outliers = misses(field,data['truth'],theta)
    i,j = divmod(scores['index'],2)
    report('ghost',start,**config,options=options,sides=sides,details=out.diagnostics[0],
           worst_theta=float(theta[i]),channel=('VV','HH')[j],misses=outliers,**scores)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('name',choices=FREQUENCIES)
    p.add_argument('--ghz',type=float)
    p.add_argument('--step',type=float,default=2.5)
    p.add_argument('--panels',type=int,default=32)
    p.add_argument('--sides',type=int,default=72)
    p.add_argument('--options',type=json.loads,default={})
    p.add_argument('--prepare',action='store_true')
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
