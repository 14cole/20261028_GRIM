"""How a material cut normal affects a polarization zero.

Single material in air. Patch only the normal selection inside _grid.
Keep the exact clipped volumes, material law and iterative tolerance.
"""
from argparse import ArgumentParser
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import solve,volume
from fullwave.native import project
from fullwave.topology import normals
from .cycle_sweeps import group
from .dual_orbits import reference
from .dual_series import setup,compare,pack,report


METHODS = ['closest','gradient','shift','average']
TRIALS = [('weak',.02,n) for n in (18,12,26,36,48)]+[
    ('solid',2.e-8,18),('magnetic',2.e-8,18),('matched',2.e-8,18),
    ('strong',2.e-8,18),('matched',.02,18),('weak',2.e-8,18)]


def proposal(method,t,points,shape,cell,lower,skin,f,cancel):
    if method=='closest':
        return normals(t)[project(t,points)[1]]
    if method=='average':
        return np.zeros_like(points)
    ids = tuple(np.rint((points-lower)/cell-.5).astype(int).T)
    if method=='gradient':
        # Average over a cell on either side. Pad with air so the
        # central derivative remains symmetric at the domain edge.
        gradient = [v[1:-1,1:-1,1:-1][ids] for v in np.gradient(-np.pad(f,1))]
    elif method=='shift':
        # Shape derivative of the fraction at fixed width, in cell units.
        def fraction(direction):
            return volume.fraction(skin,shape,lower+cell*direction,cell,cancel=cancel)[ids]
        shift = 1.e-5
        gradient = [(fraction(-e)-fraction(e))/(2*shift) for e in shift*np.eye(3)]
    else:
        raise ValueError(method)
    normal = np.column_stack(gradient)
    length = np.linalg.norm(normal,axis=1)
    valid = length>1.e-7
    normal[valid] /= length[valid,None]
    normal[~valid] = 0.
    return normal


def analyze(chi,shape,active):
    # The input has the 24 exact symmetries used in the surface test.
    # Test the entire discrete operator, including tiny cut cells.
    grid = np.zeros((*shape,*chi.shape[1:]),complex)
    grid[tuple(active.T)] = chi
    peak = abs(chi).max()
    center = (np.array(shape)-1)*.5
    largest = 0.
    for q in group():
        target = np.rint((active-center)@q+center).astype(int)
        diff = grid[tuple(target.T)]-q.T@chi@q
        largest = max(largest,float(abs(diff).max()/peak))
    total = chi.sum(0)
    aniso = total-np.trace(total,axis1=-2,axis2=-1)[:,None,None]*np.eye(3)/3
    return dict(point_error=largest,integral_error=float(abs(aniso).max()/abs(total).max()))


def grid(original,state,method,mesh,pairs,media,ghz,root,shape,d,lower,samples,cancel,info=None):
    assert len(media)==1
    history = []
    clip = volume._material_fraction
    def capture(skin,*a,**kw):
        f = clip(skin,*a,**kw)
        history.append((skin,f))
        return f

    class Lookup:
        def __init__(self,t):
            self.t = t
        def __getitem__(self,points):
            assert len(history)==1
            start,tick = perf_counter(),process_time()
            n = proposal(method,self.t,points,shape,d,lower,*history[0],cancel)
            state.update(norm_wall=perf_counter()-start,norm_cpu=process_time()-tick)
            return n
    with patch.object(volume,'_material_fraction',capture),patch.object(volume,'normals',Lookup),\
         patch.object(volume,'project',lambda t,points:(None,points)):
        active,points,chi = original(mesh,pairs,media,ghz,root,shape,d,lower,samples,cancel,info)
    if not state.get('general'):
        state['audit'] = analyze(chi,shape,active)
    return active,points,chi


def run(index,method):
    from functools import partial
    kind,ka,n = TRIALS[index]
    args = setup(kind,ka,0)
    args['options'] = dict(volume_cells=n,threads=1)
    ref = reference(kind,ka)
    state = {}
    start,tick = perf_counter(),process_time()
    with patch.object(volume,'_grid',partial(grid,volume._grid,state,method)):
        out = solve(**args)
    wall,cpu = perf_counter()-start,process_time()-tick
    x = out.field.reshape(-1,4)
    score = compare(x,ref,False)
    score.pop('misses')
    report('interface_probe',start,index=index,kind=kind,ka=ka,n=n,method=method,wall=wall,cpu_s=cpu,
           detail=out.diagnostics[0],values=pack(x),score=score,**state)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('index',type=int,choices=range(len(TRIALS)))
    p.add_argument('method',choices=[*METHODS,'all'],nargs='?',default='all')
    args = p.parse_args()
    for m in METHODS if args.method=='all' else [args.method]:
        run(args.index,m)
