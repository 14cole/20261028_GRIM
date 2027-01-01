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
            if set(spec)=={'table'}:
                cache[key] = bulk(spec,ghz,root)
            else:
                # A constant isotropic tensor, a diagonal and a scalar can
                # coincide even with air or with a neighboring table value.
                # Pick the same representation regardless of insertion order.
                scalar = {}
                for prop,record in zip(('eps','mu'),key):
                    if record[0]!='constant':
                        break
                    a = np.array(record[1]).reshape(3,3)
                    if not np.array_equal(a,np.eye(3)*a[0,0]):
                        break
                    scalar[prop] = complex(a[0,0])
                if len(scalar)==2:
                    cache[key] = bulk(scalar,ghz,root)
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


def report(dom,properties,stats,k,cancel=None):
    """Observed optical thickness on the actual mapped edges. No scalar slab substitution."""
    used = {v['interval']:v for v in stats['tensor_intervals']}
    limit = 0.
    n = 1.
    span = 0.
    for i,(eps,mu) in enumerate(properties):
        check(cancel)
        if i in used:
            q = used[i]
            magnitude = q['index']
            span = max(span,q['eps_change'],q['mu_change'])
        else:
            magnitude = float(np.sqrt(abs(eps*mu)))
        h = np.linalg.norm(dom.x[i+1]-dom.x[i],axis=1)
        n = max(n,magnitude)
        limit = max(limit,float(k*magnitude*h.max()))
    return dict(observed_index=n,maximum_change=span,max_edge_phase_rad=limit)


def warnings(data,planned,alerts,notes):
    data['planning_index'] = planned
    notes.append('World-coordinate layer tensors sampled inside each prism. '
                 'The scalar flat stack reflection tests do not apply')
    alerts.append('Experimental tensor coating. Check both the surface mesh and prism_intervals '
                  'against a finer solve. Small material features can fall between samples')
    if data['observed_index']>1.01*planned:
        alerts.append('Material index increased inside the coating. Shorten the surface edges')
    if data['maximum_change']>.25:
        alerts.append('Large material variation within one prism. Refine the mesh and the layer depth')
    if data['max_edge_phase_rad']>.5:
        alerts.append('A transverse prism edge exceeds half a radian in the coating. Increase prism_intervals')
