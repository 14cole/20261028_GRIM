"""Check the interaction between fixed coarse polarization cells and a finer wall."""
from argparse import ArgumentParser
from itertools import product
from unittest.mock import patch
import numpy as np
from fullwave import hybrid
from fullwave.native import project
from fullwave.topology import norm,normals
from .hybrid_mesh import run


def samples(t,points,d,order,rule,motion):
    closest,index = project(t,points)
    outer = normals(t)
    dist = norm(points-closest)
    sign = np.sum((points-closest)*outer[index],axis=1)
    near = (dist<.88*d)|(sign<=0)
    ids,far = np.flatnonzero(near),np.flatnonzero(~near)
    if not near.any():
        return points,far,np.ones(len(points)),0,0
    if rule=='gauss':
        g,w = np.polynomial.legendre.leggauss(order)
        g,w = g/2,w/2
    else:
        g = (np.arange(order)+.5)/order-.5
        w = np.full(order,1./order)
    ix = np.array(list(product(range(order),repeat=3)))
    x = (points[ids,None]+g[ix]*d).reshape(-1,3)
    y,tri = project(t,x)
    distance = np.einsum('ni,ni->n',x-y,outer[tri])
    ok = (distance>1.e-6*d).reshape(len(ids),-1)
    weights = np.prod(w[ix],axis=1)[None,:]*ok
    mass = weights.sum(axis=1)
    empty = ids[mass==0]
    i,j = np.nonzero(ok)
    x += np.maximum(motion*d-distance,0.)[:,None]*outer[tri]
    patch = closest[empty]+max(motion,.04)*d*outer[index[empty]]
    taps = np.concatenate([points[far],x[i*len(ix)+j],patch])
    owners = np.r_[far,ids[i],empty]
    coeff = np.r_[np.ones(len(far)),weights[i,j]/mass[i],np.ones(len(empty))]
    return taps,owners,coeff,len(ids),len(empty)


if __name__=='__main__':
    a = ArgumentParser()
    a.add_argument('rule',choices=['gauss','midpoint'])
    a.add_argument('order',type=int)
    a.add_argument('motion',type=float)
    a.add_argument('--minimum',type=int,default=650)
    args = a.parse_args()
    def shifted(t,p,d,order=None):
        return samples(t,p,d,args.order,args.rule,args.motion)
    from . import hybrid_mesh
    from .metrics import report
    def write(key,start,**kw):
        report(key,start,order=args.order,rule=args.rule,minimum_clearance=args.motion,**kw)
    with patch.object(hybrid,'_taps',shifted),patch.object(hybrid_mesh,'report',write):
        run(args.minimum)
