"""Separate calibration examples for local warning rules. No aircraft or unseen profiles."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np

from fullwave import solve
from fullwave.materials import C0
from orchestration.checks.full_wave import bodies
from . import compete_report, ghost_compare, rim_compete, tip_trial, tip_report
from .metrics import report, score


METAL = ('fin','duct','washer')
LOADED = ('disk-loaded','disk-inductive','disk-capacitive','washer-inductive')
POINTS = ('cone','ogive')
MEDIA = ('layer','cap','thin','divided')
KEYS = (*METAL,*LOADED,*POINTS,*MEDIA)
PROFILES = ('coarse','standard')


def inputs(name):
    if name in METAL+LOADED:
        tag,kind,g,_ = rim_compete.TARGETS[name]
        curve = rim_compete.profile(tag)
        t = bodies.turned(curve,rim_compete.SIDES)[:,:,[0,2,1]]*[1.,-1.,1.]
        control = compete_report.restore()[name,'reference']
        model = {} if kind=='pec' else rim_compete.model(kind)
        return t,model,g,90.-rim_compete.THETA,control
    if name in POINTS:
        t = bodies.turned(tip_trial.profile(name),96)[:,:,[0,2,1]]*[1.,-1.,1.]
        return t,{},2.4,90.-np.arange(181.),tip_report.fields(name+'-2.4-ghost')
    if name in MEDIA:
        mesh,model = ghost_compare.mesh(name,96)
        g = ghost_compare.FREQUENCIES[name]
        file = Path('scratch')/f'ghost-{name}-{g:g}-2.5-32.npz'
        with np.load(file,allow_pickle=False) as f:
            return mesh,model,g,90.-f['theta'],f['truth']
    raise ValueError(name)


def run(name,profile,plan):
    t,model,ghz,el,control = inputs(name)
    xyz = t[0] if isinstance(t,tuple) else t
    span = float(np.linalg.norm(np.ptp(xyz.reshape(-1,3),axis=0)))
    kwargs = dict(verify=True,threads=4,algorithm='auto' if name in MEDIA else 'dense')
    if profile=='coarse':
        kwargs.update(quality='survey',minimum=192,spacing=.225,grading=.85)
    args = dict(name=name,ghz=ghz,profile=profile,options=kwargs,kR=np.pi*ghz*1.e9/C0*span)
    start = perf_counter()
    try:
        out = solve(t,[ghz],[0.],el,**model,options=kwargs,plan=plan)
    except ValueError as e:
        return report('refused',start,**args,reason=str(e))
    if plan:
        return report('plan',start,**args,details=out)
    elapsed = perf_counter()-start
    fine,coarse = [x[0,:,0] for x in out.comparison()]
    assert fine.shape==coarse.shape==(len(el),4) and control.shape==(len(el),2)
    d, = out.diagnostics
    assert 'mesh_comparison' in d
    def complex_data(a):
        return np.ascontiguousarray(a).view(float).tolist()
    report('checked',start,**args,elapsed=elapsed,details=d,elevation=el.tolist(),
           fine=complex_data(fine),coarse=complex_data(coarse),control=complex_data(control),
           **score(fine[:,:2],control))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=KEYS)
    p.add_argument('profile',choices=PROFILES)
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
