"""Extra gradients or through-thickness polynomials on the tangential Whitney wedge."""
from argparse import ArgumentParser
from functools import partial
from itertools import product

import numpy as np

from fullwave.assembly import quadrature
from fullwave.prisms import check_jacobian,reference,G,T,J,K
from fullwave.topology import check
from .sheared import NAMES,SIDES,SLOPES,trial


EXTRA = dict(gradient=1,normal=1,quadratic=4)


def basis(l,w,method):
    """Original nine, three edge moments, then three optional face bubbles."""
    e,c = reference(l,w)
    b = w*(1.-w)
    f = 1.-2.*w
    p = f*l[:,None]*T
    h = np.zeros_like(p)
    if method=='normal':
        h = f*np.cross(G,T)
    else:
        p += b*G
    fields = [e,p]
    curls = [c,h]
    if method=='quadratic':
        tangential = l[J,None]*G[K]-l[K,None]*G[J]
        fields.append(b*tangential)
        curls.append(f*np.cross(T,tangential)+2.*b*np.cross(G[J],G[K]))
    return np.vstack(fields),np.vstack(curls)


def element(bottom,top,k,eps,mu,order,cancel=None,*,method):
    delta = top-bottom
    minimum = check_jacobian(bottom,delta)
    size = 15 if method=='quadratic' else 12
    z = np.zeros((len(top),size,size),complex)
    volume = 0.
    grid,weights = np.polynomial.legendre.leggauss(order)
    for w,a in zip((grid+1.)*.5,weights*.25):
        points = bottom+w*delta
        for v in quadrature('six'):
            check(cancel)
            l = v[:3]
            jac = np.concatenate((points[:,1:]-points[:,:1],(l@delta)[:,None,:]),axis=1)
            det = np.linalg.det(jac)
            mass,curl = basis(l,w,method)
            e = mass@np.linalg.inv(jac).transpose(0,2,1)
            h = (curl@jac)/det[:,None,None]
            weight = a*v[3]*det
            volume += weight.sum()
            z += weight[:,None,None]*((h@h.transpose(0,2,1))/mu-k*k*eps*(e@e.transpose(0,2,1)))
    return z,volume,minimum


def options(method):
    return dict(local_form=partial(element,method=method),extra=EXTRA[method])


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--methods',nargs='+',choices=EXTRA,default=list(EXTRA))
    p.add_argument('--names',nargs='+',choices=NAMES,default=NAMES)
    args = p.parse_args()
    for name,side,n,s,method in product(args.names,SIDES,(1,2,4),SLOPES,args.methods):
        trial(name,side,n,s,method=method,**options(method))
