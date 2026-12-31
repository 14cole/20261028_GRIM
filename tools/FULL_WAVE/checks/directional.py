"""Surface tensors against a separate Galerkin solve on rings."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np
from fullwave import solve
from orchestration.checks.full_wave import bodies
from .flange import geometry,model
from .ghost_compare import misses
from .metrics import report,score
from .ring_runs import LEVELS
from .ring_trace import backscatter

FREQUENCY = 1.2
THETA = np.arange(0.,180.1,2.5)
RADIUS = .093
CASES = ('disk','drum','bonded')


def principal(radius,z,tangent,sheet):
    axial = tangent[:,1,None]**2
    transverse = 75.+25j+(30.+8j)*z/.055
    parallel = 145.+55j-(25.+10j)*z/.055
    return (np.where(sheet[:,None],45.+12j+(155.+35j)*(radius/RADIUS)**2,
                     (1.-axial)*transverse+axial*parallel),
            np.where(sheet[:,None],45.+12j,transverse))


def radial(points_m,ghz):
    p = points_m/RADIUS
    p[:,2] = 0.
    return (45.+12j)*np.eye(3)+(155.+35j)*p[:,:,None]*p[:,None,:]


def ring(name):
    if name=='disk':
        return [(1,1,0,0,[(0.,0.),(RADIUS,0.)])],{},{1:1.}
    obj = geometry('both',0.)
    if name=='drum':
        return obj[0][:2],obj[1],obj[2]
    return obj


def surface(name,sides):
    if name=='disk':
        t = bodies.turned([(0.,0.),(RADIUS,0.)],sides)
        return t[:,:,[0,2,1]]*[1.,-1.,1.],{'*':dict(sheet=radial)}
    obj,blocks = model('both',0.,sides)
    if name=='drum':
        t,b,names = obj
        obj = (t[b<2],b[b<2],names[:2])
        del blocks['2']
    else:
        blocks['2']['sheet'] = radial
    for i in ('0','1'):
        # Cover the small end-cap motion during surface fitting with the
        # same linear law. The original mesh spans [-.055,.055].
        blocks[i]['impedance'] = dict(axis='z',at_m=[-.0605,.0605],values=[
            dict(diagonal=[[42,16.2],[42,16.2],[172.5,66]]),
            dict(diagonal=[[108,33.8],[108,33.8],[117.5,44]])])
    return obj,blocks


def run(name,level,minimum,sides,plan,quality,reduction):
    path = Path('scratch')/f'directional-{name}'
    path.parent.mkdir(exist_ok=True)
    cfg = dict(name=name,level=level,ghz=FREQUENCY)
    tic = perf_counter()
    if level:
        truth,diag = backscatter(ring(name),FREQUENCY,THETA,principal=principal,**LEVELS[level])
        file = f'{path}-{level}.npz'
        np.savez(file,truth=truth,theta=THETA)
        check = {}
        if level!='medium':
            prev = {'fine':'medium','tight':'fine'}[level]
            with np.load(f'{path}-{prev}.npz') as f:
                check = dict(**score(f['truth'],truth),misses=misses(f['truth'],truth,THETA))
        return report('principal',tic,**cfg,previous=check,save=file,**diag)
    mesh,blocks = surface(name,sides)
    cfg.update(minimum=minimum,quality=quality,sides=sides,reduction=reduction)
    opts = dict(minimum=minimum,quality=quality,threads=1,precision='double',
                symmetry=reduction!='off',algorithm='dense' if reduction=='mirror' else 'auto',
                smooth_rings=reduction=='smooth')
    try:
        result = solve(mesh,[FREQUENCY],[0.],90.-THETA,blocks=blocks,options=opts,plan=plan)
    except ValueError as exc:
        return report('refused',tic,**cfg,reason=str(exc))
    if plan:
        return report('plan',tic,**cfg,details=result[0])
    field = result.field[0,:,0]
    with np.load(f'{path}-tight.npz') as f:
        np.testing.assert_array_equal(THETA,f['theta'])
        truth = f['truth']
    suffix = '' if reduction=='off' else f'-{reduction}'
    file = f'{path}-{minimum}-{quality}-{sides}{suffix}.npz'
    np.savez(file,field=field,theta=THETA)
    report('triangle',tic,**cfg,save=file,details=result.diagnostics[0],
           cross_m=float(abs(field[:,2:]).max()),misses=misses(field[:,:2],truth,THETA),
           **score(field[:,:2],truth))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CASES)
    p.add_argument('--level',choices=('medium','fine','tight'))
    p.add_argument('--minimum',type=int,default=1000)
    p.add_argument('--sides',type=int,default=32)
    p.add_argument('--quality',default='standard')
    p.add_argument('--reduction',choices=('off','auto','mirror','smooth'),default='off')
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
