"""Experiment with axial partitions that avoid cutting through dense fin junctions.

Use the original Galerkin matrix, orbit order and leaf count. Move only the
strip boundaries. Keep these trials separate from the production RAM model.
"""
from __future__ import annotations
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import sys
import numpy as np

from fullwave import solve,axial,reciprocal
from fullwave.direct import support_points
from .baseline import fixture
from .metrics import report,score
from .coated_suite import model


def spans(operator,raw):
    """Smallest interval containing all support triangles, in wavelengths."""
    xyz = support_points(operator)
    direction = np.ptp(xyz,axis=0).argmax()
    a = np.full(operator.size,np.inf)
    b = np.full(operator.size,-np.inf)
    for op in getattr(operator,'ops',[operator]):
        y = op.t[:,:,direction]
        begin,end = y.min(axis=1),y.max(axis=1)
        coeff = op.map.tocoo()
        tri = (coeff.row//3)%len(y)
        np.minimum.at(a,coeff.col,begin[tri])
        np.maximum.at(b,coeff.col,end[tri])
    scale = operator.k0/(2*np.pi)
    return a[raw]*scale,b[raw]*scale


def cost(x,low,high,style):
    """One score per legal gap between consecutive representative currents."""
    v = .5*(x[1:]+x[:-1])
    front = (np.searchsorted(np.sort(low),v,side='right')-
             np.searchsorted(np.sort(high),v,side='left')).astype(float)
    def halo(r):
        left = np.arange(1,len(x))-np.searchsorted(x,v-r)
        right = np.searchsorted(x,v+r,side='right')-np.arange(1,len(x))
        return np.sqrt(left*right)
    def norm(y):
        return y/max(1.,float(np.median(y)))
    near,far = halo(.16),halo(.55)
    if style=='front':
        score = norm(front)
    elif style=='halo':
        score = .7*norm(near)+.3*norm(far)
    else:
        score = .5*norm(front)+.35*norm(near)+.15*norm(far)
    # Two traces often have precisely the same centers. Discourage splitting
    # them but keep the problem feasible even at a large planar end.
    score += np.diff(x)<1.e-9
    return (np.r_[np.inf,score,np.inf],np.r_[0.,front,0.],np.r_[0.,near,0.])


def divide(score,count,max_change):
    """Place the largest joins first. Keep a feasible width at every leaf."""
    assert (count&(count-1))==0
    total = len(score)-1
    mean = total/count
    small,large = int(mean*(1.-max_change)),int(np.ceil(mean*(1.+max_change)))
    cuts = np.zeros(count+1,int)
    cuts[-1] = total
    def visit(i,j):
        if j==i+1:
            return
        h = (j-i)//2
        a,b = cuts[i],cuts[j]
        lo = max(a+h*small,b-h*large)
        hi = min(a+h*large,b-h*small)
        indices = np.arange(lo,hi+1)
        balance = (indices-(a+b)*.5)/(h*mean)
        shift = (indices-(i+h)*mean)/mean
        penalty = 4.*balance**2+.018*shift**2
        cuts[i+h] = indices[np.argmin(score[indices]+penalty)]
        visit(i,i+h)
        visit(i+h,j)
    visit(0,count)
    assert np.diff(cuts).min()>=small and np.diff(cuts).max()<=large
    return cuts


def partition(layout,operator,kind):
    raw,cuts,parts,x,sources,ends = layout
    if x[raw[-1]]-x[raw[0]]<1.:
        raise ValueError('The axial partition experiment needs an elongated body')
    count = len(cuts)-1
    low,high = spans(operator,raw)
    val,front,near = cost(x[raw],low,high,kind)
    new = cuts if kind=='even' else divide(val,count,.39 if kind=='loose' else .2)
    # The order inside each sector is unchanged. Only repartition its rows,
    # and use the same change for every image in the packed source order.
    owners = np.full(operator.size,-1)
    for p in parts:
        p.cuts = np.searchsorted(p.rows,new)
        for lift in p.lifts:
            active = np.flatnonzero(np.diff(lift.indptr))
            owners[active] = p.rows[lift.indices]
        if np.min(np.diff(p.cuts))<1:
            raise ValueError('Empty sector leaf after adjustment')
    assert np.min(owners)>=0 and np.all(np.diff(owners[sources])>=0)
    edges = np.searchsorted(owners[sources],new)
    np.testing.assert_array_equal(np.searchsorted(owners[sources],cuts),ends)
    info = dict(cuts=new.tolist(),front=front[new].tolist(),neighbors=near[new].tolist(),
                positions=x[raw[np.minimum(new,len(raw)-1)]].tolist(),
                leaf_min=int(min(np.diff(p.cuts).min() for p in parts)),
                leaf_max=int(max(np.diff(p.cuts).max() for p in parts)))
    return (raw,new,parts,x,sources,edges),info


def run(kind,ghz,leaf,style,reference,tag,plan,threshold):
    t,az,el,_ = fixture('rocket',ghz)
    opts = dict(quality='survey',algorithm='axial' if kind=='pec' else 'symmetric',
                leaf_size=leaf,threads=4)
    extra = {} if kind=='pec' else model(kind)
    if kind=='layer':
        opts.update(miter_limit=12.)
    layout = axial._layout
    data = dict(kind=kind,ghz=ghz,options=opts,style=style,threshold=threshold,
                tag=tag or f"{style}-{threshold}",reference=reference)
    ref = Path('scratch')/f'{reference}-rocket-{ghz:g}.npy'
    x = np.load(ref) if not plan else None
    a,ia = np.unique(az,return_inverse=True)
    e,ie = np.unique(el,return_inverse=True)
    def configured(op,blocks,count,symmetric=False):
        orig = layout(op,blocks,count,symmetric)
        adjusted,data['partition'] = partition(orig,op,style)
        return adjusted
    print(kind,ghz,style,leaf,threshold,file=sys.stderr,flush=True)
    start = perf_counter()
    try:
        if plan:
            from .axial_cost import setup
            p = setup(ghz,kind,'survey',leaf,1.e-5,4,None)
            count = 1<<p.diagnostics['hierarchy']['depth']
            configured(p.operator,p.blocks,count,kind!='pec')
            return report('layout',start,**data,dof=p.operator.size)
        with patch.object(axial,'_layout',configured),patch.object(reciprocal,'MIN_SIZE',threshold):
            out = solve(t,[ghz],a,e,**extra,options=opts)
    except ValueError as exc:
        return report('refused',start,**data,reason=str(exc))
    wall = perf_counter()-start
    field = out.field[ia.ravel(),ie.ravel(),0]
    d = out.diagnostics[0]
    path = Path('scratch')/f"cuts-{kind}-{leaf}-{data['tag']}-rocket-{ghz:g}.npy"
    np.save(path,field)
    report('layout_fields',start,**data,details=d,save=str(path),wall_s=wall,
        leak_m=float(abs(field[:,2:]).max()),**score(field[:,:2],x[:,:2]))


if __name__=='__main__':
    args = ArgumentParser()
    args.add_argument('style',choices=['even','front','halo','both','loose'])
    args.add_argument('--kind',choices=['loaded','pec','layer'],default='loaded')
    args.add_argument('--ghz',type=float,default=3.)
    args.add_argument('--leaf',type=int,default=1280)
    args.add_argument('--reference',default='loaded-dense')
    args.add_argument('--tag',default='')
    args.add_argument('--threshold',type=int,default=1536)
    args.add_argument('--plan',action='store_true')
    run(**vars(args.parse_args()))
