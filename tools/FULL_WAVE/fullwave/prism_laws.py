"""Quadrature of reciprocal materials in world coordinates on a fitted layer."""
from __future__ import annotations

import numpy as np

from .materials import bulk
from .spatial import sampler,medium_key
from .subcell import validate
from .topology import check


def spectral(a):
    """Largest singular value over a batch of sampled complex tensors."""
    return float(np.linalg.norm(a,ord=2,axis=(1,2)).max())


class Property:
    """A scalar or symmetric tensor channel evaluated at actual physical points."""
    def __init__(self,spec,ghz,root,key):
        self.sample = sampler(spec,ghz,root,key)
        self.key = key

    def __call__(self,p):
        x = validate(self.sample(p),self.key,polarization=False)
        return .5*(x+x.transpose(0,2,1))


def media_at(materials,root,ghz):
    """Only literal equality of the constitutive laws removes a material boundary."""
    found = {'air':(1.+0j,1.+0j)}
    cache = {}
    for name,spec in materials.items():
        if not name or name in ('pec','air'):
            raise ValueError('The material names air and pec are reserved')
        key = medium_key(spec)
        if key not in cache:
            if set(spec)=={'table'} or not any(callable(v) or isinstance(v,dict)
                                                for v in spec.values()):
                cache[key] = bulk(spec,ghz,root)
            else:
                cache[key] = tuple(Property(spec.get(q,1.),ghz,root,q) for q in ('eps','mu'))
        pair = cache[key]
        if not callable(pair[0]) and any(v.real<=0. for v in pair):
            raise ValueError('Each property in a prism stack must have positive real part')
        found[name] = pair
    return found


def planning_index(mesh,pairs,media,cancel=None):
    """Sample only interfaces incident to each material. Gradients may have local domains."""
    index = 1.
    for name,(eps,mu) in media.items():
        check(cancel)
        if not any(name in pair for pair in pairs):
            continue
        if not callable(eps):
            index = max(index,float(np.sqrt(abs(eps*mu))))
            continue
        e = m = 0.
        tags = np.array([name in pair for pair in pairs])
        faces = mesh.faces[tags[mesh.block]]
        for lo in range(0,len(faces),2048):
            check(cancel)
            q = mesh.points[faces[lo:lo+2048]]
            p = np.vstack((q.reshape(-1,3),q.mean(1)))
            e = max(e,spectral(eps(p)))
            m = max(m,spectral(mu(p)))
        index = max(index,float(np.sqrt(e*m)))
    return index


class Samples:
    """Record extrema over all quadrature sites and variation inside each cell."""
    def __init__(self):
        self.n = 0
        self.maximum = [0.,0.]
        self.difference = [0.,0.]
        self.first = [None,None]

    def observe(self,pair):
        self.n += len(pair[0])
        for i,value in enumerate(pair):
            self.maximum[i] = max(self.maximum[i],spectral(value))
            if self.first[i] is None:
                self.first[i] = value
            else:
                ref = self.first[i]
                ratio = np.linalg.norm(value-ref,axis=(1,2))/np.linalg.norm(ref,axis=(1,2))
                self.difference[i] = max(self.difference[i],float(ratio.max()))

    def include(self,summary):
        for i,name in enumerate(('eps','mu')):
            summary[name+'_max'] = max(summary.get(name+'_max',0.),self.maximum[i])
            summary[name+'_change'] = max(summary.get(name+'_change',0.),self.difference[i])
        summary['sites'] = summary.get('sites',0)+self.n
        summary['index'] = float(np.sqrt(summary['eps_max']*summary['mu_max']))
