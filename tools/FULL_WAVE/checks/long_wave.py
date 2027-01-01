"""Use all four channels of the far field to test loss at small electrical size."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np

from fullwave import solve
from fullwave.materials import C0,ETA0
from orchestration.checks.full_wave.bodies import ball_mesh

from .coated_suite import model
from .equations import radial
from .metrics import report
from .prism_sweeps import pack
from .tensor_cases import directions,compare
from .tensor_reference import R,CENTER,PROFILES,coefficients,pattern


BODIES = ('pec','efie','loaded','dielectric')
SCALES = (.3,.03,.003,.00051)


def truth(kind,x,mono=False):
    az,el,tx = directions(mono)
    profile = PROFILES['constant']
    if kind=='loaded':
        z = complex(*model('loaded')['blocks']['*']['impedance'])/ETA0
        r,h = radial(np.arange(1,9),x)
        a = (r[:,1]-1j*z*r[:,0])/(h[:,1]-1j*z*h[:,0])
        b = (r[:,0]+1j*z*r[:,1])/(h[:,0]+1j*z*h[:,1])
        ab = a,b
    else:
        ab = coefficients(profile,x,degree=8,metal=kind!='dielectric',analytic=True)
    return pattern(ab,x/R,np.repeat(az,len(el)),np.tile(el,len(az)),tx)


def job(kind,x,minimum,mono=False):
    az,el,tx = directions(mono)
    cfg = dict(threads=1,minimum=minimum,compress_rhs=False,angular_interpolation=False)
    material = {}
    if kind=='efie':
        cfg['share'] = 0.
    elif kind=='loaded':
        material = model(kind)
    elif kind=='dielectric':
        p = PROFILES['constant']
        material = dict(blocks={'*':dict(minus='v',plus='air')},
                        materials=dict(v=dict(eps=p.eps[0],mu=p.mu[0])))
    return dict(mesh=ball_mesh(R,3)+CENTER,frequencies=[x*C0/(R*2.e9*np.pi)],
                azimuths=az,elevations=el,transmitter=tx,progress=None,options=cfg,**material)


def run(kind,x,minimum,mono,loop_tree=False,power=False):
    data = job(kind,x,minimum,mono)
    if loop_tree:
        data['options']['algorithm'] = 'loop_tree'
    if power:
        data['options']['power_check'] = 'lossless'
    if minimum==0:
        del data['options']['minimum']
    y = truth(kind,x,mono)
    meta = dict(kind=kind,ka=x,mono=mono,minimum=minimum,ghz=data['frequencies'][0],loop_tree=loop_tree,
                options=data['options'])
    start,cpu = perf_counter(),process_time()
    try:
        out = solve(**data)
    except ValueError as exc:
        report('long_refused',start,**meta,cpu_s=process_time()-cpu,reason=str(exc))
        return
    ticks,wall = process_time()-cpu,perf_counter()-start
    f = out.field.reshape(-1,4)
    report('long_wave',start,**meta,cpu_s=ticks,wall=wall,detail=out.diagnostics[0],
           score=compare(f,y,mono),truth=pack(y),values=pack(f))


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('kind',choices=BODIES)
    parser.add_argument('x',type=float)
    parser.add_argument('minimum',type=int,nargs='?',default=300)
    parser.add_argument('--mono',action='store_true')
    parser.add_argument('--loop-tree',action='store_true')
    parser.add_argument('--power',action='store_true')
    run(**vars(parser.parse_args()))
