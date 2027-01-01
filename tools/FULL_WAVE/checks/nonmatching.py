"""Test contacts where only part of a seam shares vertex coordinates."""
from argparse import ArgumentParser
from itertools import product
from time import perf_counter
from unittest.mock import patch
from contextlib import nullcontext

import numpy as np
from scipy.spatial.transform import Rotation

from fullwave.topology import (prepare_pec,orient,contacts,norm,
                               winding,signed_volume)
from orchestration.checks.full_wave.bodies import box
from .metrics import report


C = (0.,0.,0.,4.,4.,4.)
CASES = {
    'corner-union':[C,(0,0,0,5,3,2)],
    'edge-union':[C,(0,0,0,4,2,6)],
    'edge-touch':[C,(0,0,4,4,2,6)],
    'point-touch':[C,(0,0,4,1,3,5)],
    'opposite-ends':[C,(0,0,0,1,4,8),(3,0,0,4,4,8)],
    'nested':[C,(0,0,0,1,3,2)],
    'buried':[C,(0,0,0,1,4,3),(2,1,0,4,4,4)],
    'cross':[C,(1,-1,0,3,5,4),(-1,1,0,5,3,4)],
    'notch':[C,(0,0,4,4,2,6),(0,2.0001,4,4,4,6)],
    'sliver':[C,(0,0,3.999,4,2,6)],
    'gap':[C,(0,0,4.001,4,2,6)],
    'stair':[C,(4,0,0,8,4,2),(8,0,0,10,4,1)],
    'duplicate-side':[C,(0,0,4,4,4,6),(0,0,6,2,4,7)],
    'three-at-line':[C,(0,0,4,4,2,6),(0,2,4,4,4,7)],
    'vertex-only':[C,(4,4,4,6,7,5)],
    'edge-only':[C,(0,4,4,4,7,5)],
    'partial-line':[C,(1,4,4,3,7,5)],
    'invalid-hole':[C,(0,0,4,1,2,5)],
    'invalid-flap':[C,(0,0,4,4,1,5)],
}
REJECT = {'vertex-only','edge-only','partial-line','invalid-hole','invalid-flap'}
MODES = ['ordered','labeled','mixed']
SCALE = .027
SHIFT = [-.017,.32,.129]


def oracle(bounds):
    """Integrate the Cartesian indicator and its jumps without any polygon test."""
    axes = [np.unique(bounds[:,:,k]) for k in range(3)]
    delta = [np.diff(u) for u in axes]
    center = [(u[:-1]+u[1:])*.5 for u in axes]
    samples = np.stack(np.meshgrid(*center,indexing='ij'),axis=-1)
    occ = np.zeros(samples.shape[:-1],bool)
    for a,b in bounds:
        occ |= np.all((a<samples)&(samples<b),axis=-1)
    volume = np.einsum('ijk,i,j,k',occ,*delta)
    area = 0.
    for i in range(3):
        work = np.moveaxis(occ,i,0)
        jump = np.diff(work,axis=0,prepend=False,append=False)
        area += np.einsum('ijk,j,k->',jump,*(d for j,d in enumerate(delta) if j!=i))
    return float(volume*SCALE**3),float(area*SCALE**2),samples.reshape(-1,3),occ.ravel()


def build(name,mode,seed):
    rng = np.random.default_rng(seed)
    transform = Rotation.random(random_state=rng).as_matrix() if seed%2 else np.eye(3)
    def move(p):
        return (p*SCALE)@transform.T+SHIFT
    bounds = np.array(CASES[name],float).reshape(-1,2,3)
    v,s,x,y = oracle(bounds)
    parts = [box(a,b) for a,b in bounds]
    if name=='invalid-hole':
        parts[0] = parts[0][1:]
    if name=='invalid-flap':
        parts[1] = np.concatenate([parts[1],[[[0,1,5],[4,1,5],[1,1,8]]]])
    t = np.concatenate(parts)
    labels = np.repeat(np.arange(len(parts)),list(map(len,parts)))
    if mode!='ordered':
        changed = rng.random(len(t))<.5
        t[changed] = t[changed,::-1]
        p = rng.permutation(len(t))
        t,labels = t[p],labels[p]
    return move(t),labels if mode=='labeled' else None,(v,s,move(x),y)


def run(name,mode,seed):
    t,b,(v,s,x,y) = build(name,mode,seed)
    args = dict(name=name,mode=mode,seed=seed,valid=name not in REJECT,
                expected_volume=v,expected_area=s,cells=len(y),triangles=len(t))
    start = perf_counter()
    try:
        m = prepare_pec(t,b)
    except ValueError as e:
        return report('refused',start,**args,reason=str(e))
    end = perf_counter()
    _,closed = orient(m)
    a = m.triangles
    area = .5*norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])).sum()
    args.update(assembly_s=end-start,notes=m.notes,panels=len(a),components=len(closed),
                all_closed=bool(closed.all()),contacts=len(contacts(m)),
                volume_error=float(abs(signed_volume(a)/v-1.)),
                area_error=float(abs(area/s-1.)),cell_error=float(max(abs(winding(a,x)-y))))
    report('union',start,**args)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--regular-only',action='store_true')
    p.add_argument('--names',nargs='+',choices=list(CASES),default=list(CASES))
    p.add_argument('--seeds',nargs='+',type=int,default=[208,209,210,211])
    args = p.parse_args()
    from fullwave import bonds,topology
    def close(t,b,weld,cancel,*,paired):
        return topology._prepare_connected(t,b,weld=weld,cancel=cancel,join=False)
    with patch.object(bonds,'_assemble_pec',close) if args.regular_only else nullcontext():
        for q in product(args.names,MODES,args.seeds):
            run(*q)
