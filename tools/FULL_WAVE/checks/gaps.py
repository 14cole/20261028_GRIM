"""All-channel gap sweep using a converged two-sphere multipole comparator."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter
import json
import numpy as np
from scipy.spatial.transform import Rotation

from .axis_pair import fields
from .metrics import score,report
from .multipoles import Ball
from orchestration.checks.full_wave.bodies import ball_mesh,turned
from fullwave import solve

AZ = np.array([0.,29.,61.,90.])
EL = np.linspace(-90.,90.,25)
ROT = Rotation.from_rotvec([.13,.47,-.3]).as_matrix()
GHZ = 1.05
R = .05
LOAD = dict(pec=[None,None],mixed=[None,(2.35-.12j,1.32-.05j)],
            bulk=[(3.7-.32j,1.1-.08j),(2.35-.12j,1.32-.05j)],
            opaque=[82.+11j,63.+117j])


def model(kind,gap):
    balls,specs,media = [],{},{}
    for i,v in enumerate(LOAD[kind]):
        center = (0.,0.,(2*i-1)*(R+gap/2))
        label = str(i)
        wall = specs[label] = dict(minus='pec',plus='air')
        if isinstance(v,tuple):
            balls.append(Ball(center,R,v))
            media[label] = dict(eps=v[0],mu=v[1])
            wall['minus'] = label
        elif v is not None:
            balls.append(Ball(center,R,impedance=v))
            wall['impedance'] = v
        else:
            balls.append(Ball(center,R))
    return balls,dict(blocks=specs,materials=media)


def geometry(balls,shape):
    if shape=='ico':
        skin = ball_mesh(R,4)
    else:
        t = np.linspace(0.,np.pi,81)
        profile = np.c_[R*np.sin(t),R*np.cos(t)]
        profile[[0,-1],0] = 0.
        skin = turned(profile,96)[:,:,[0,2,1]]*[1.,-1.,1.]
    return (np.concatenate([(skin+b.center)@ROT.T for b in balls]),
            np.repeat(np.arange(len(balls)),len(skin)),tuple(str(i) for i in range(len(balls))))


def errors(f,truth):
    summary = score(f,truth)
    j,k = divmod(summary['index'],4)
    summary.update(worst_az=float(AZ[j//len(EL)]),worst_el=float(EL[j%len(EL)]),channel=('VV','HH','VH','HV')[k])
    mask = abs(truth)<abs(truth).max()*1.e-10
    flag = abs(truth)<abs(truth).max()*.01
    err = 20*np.log10(np.maximum(abs(f),1.e-100)/np.maximum(abs(truth),1.e-100))
    summary.update(null_count=int(mask.sum()),null_m=float(abs(f[mask]).max(initial=0.)),
                   weak_finite_max=float(abs(err[flag & ~mask]).max(initial=0.)),
                   weak_finite_misses=int(np.sum(flag & ~mask & (abs(err)>3.))),
                   misses=[[float(AZ[j//len(EL)]),float(EL[j%len(EL)]),('VV','HH','VH','HV')[k],
                            float(err[j,k]),bool(flag[j,k])]
                           for j,k in np.argwhere((abs(err)>3.) & ~mask)])
    return summary


def run(kind,mm,prepare,degree,options,shape,plan):
    path = Path('scratch')/f'pair-{kind}-{mm:g}mm.npz'
    path.parent.mkdir(exist_ok=True)
    balls,data = model(kind,mm*.001)
    args = dict(ghz=GHZ,kind=kind,mm=mm)
    if prepare:
        az,el = np.repeat(AZ,len(EL)),np.tile(EL,len(AZ))
        sequence = [max(12,degree//2),degree]
        prev = fields(balls,GHZ,az,el,degree=sequence[0],band=8,rotation=ROT)
        start = perf_counter()
        truth = fields(balls,GHZ,az,el,degree=sequence[1],band=11,extra=7,rotation=ROT)
        summary = errors(prev,truth)
        report('spheres',start,**args,degrees=sequence,**summary)
        np.savez(path,truth=truth,prev=prev,degrees=sequence)
        return
    start = perf_counter()
    args.update(options=options,shape=shape)
    try:
        result = solve(geometry(balls,shape),[GHZ],AZ,EL,**data,options=options,plan=plan)
    except ValueError as exc:
        report('refused',start,**args,reason=str(exc))
        return
    if plan:
        report('plan',start,**args,details=result[0])
        return
    value = result.field.reshape(-1,4)
    with np.load(path) as f:
        high = f['truth']
        ref_error = float(abs(high-f['prev']).max()/abs(high).max())
        degrees = f['degrees'].tolist()
    report('gaps',start,**args,details=result.diagnostics[0],reference_change=ref_error,
           degrees=degrees,**errors(value,high))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=LOAD)
    p.add_argument('mm',type=float)
    p.add_argument('--degree',type=int,default=48)
    p.add_argument('--shape',choices=('ico','rings'),default='ico')
    p.add_argument('--prepare',action='store_true')
    p.add_argument('--plan',action='store_true')
    p.add_argument('--options',type=json.loads,default={})
    run(**vars(p.parse_args()))
