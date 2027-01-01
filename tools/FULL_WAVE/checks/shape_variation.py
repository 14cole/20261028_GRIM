"""Normal displacement of a closed PEC surface with two solved current columns."""
from __future__ import annotations

import numpy as np

from fullwave.assembly import quadrature,waves
from fullwave.direct import solve_blocks
from fullwave.native import project
from fullwave.symmetry import fold_looks
from fullwave.topology import norm,normals


def solve_currents(p,r,pol,threads):
    """Back-project every active sector to keep full solutions for this small trial."""
    v,q,unfold = fold_looks(p.symmetry,p.k,r,pol)
    rhs,receive = waves(p.mesh,p.electric,p.k,v,q,share=p.operator.share,threads=threads)
    x = np.zeros_like(rhs)
    def take(sl):
        def add(lift,u):
            x[:,2*sl.start:2*sl.stop] += lift@u
        return add
    field = solve_blocks(p.operator,p.blocks,rhs,receive,threads=threads,precision='double',
                         compress_rhs=False,observe=take)
    direct = np.einsum('tia,tib->iab',receive.reshape(len(x),-1,2),x.reshape(len(x),-1,2))
    np.testing.assert_allclose(field,(-1j*p.k/(4*np.pi))*direct,
                               atol=1.e-12*abs(field).max(),rtol=1.e-12)
    return v,q,field,x,unfold


def reference_surface(points,line,axis):
    """Closest point on the smooth revolution of a polygonal line, or on a sphere."""
    if np.isscalar(line):
        return line*points/norm(points)[:,None]
    a,b = np.asarray(line[:-1]),np.diff(line,axis=0)
    radial = points.copy()
    radial[:,axis] = 0.
    rho = norm(radial)
    x = np.column_stack([rho,points[:,axis]])
    u = np.einsum('bri,ri->br',x[:,None]-a,b)/np.sum(b*b,axis=1)
    q = a+b*u.clip(0.,1.)[:,:,None]
    j = np.argmin(((q-x[:,None,:])**2).sum(-1),axis=1)
    chosen = q[np.arange(len(q)),j]
    result = radial*(chosen[:,0]/np.maximum(rho,1.e-30))[:,None]
    result[:,axis] = chosen[:,1]
    return result


def displacements(t,cad,rule,body=None):
    n = normals(t)
    x = rule[:,:3]@t
    pos = x.reshape(-1,3)
    y,indices = project(cad,pos)
    assert np.min(indices)>=0
    delta = y.reshape(x.shape)-x
    dot = lambda v: np.einsum('tqi,ti->tq',v,n)
    h = dot(delta)
    old = normals(cad)[indices].reshape(x.shape)
    cosine = dot(old)
    plane = np.einsum('tqi,tqi->tq',delta,old)/np.maximum(cosine,.5)
    # Intersect the local normal with the old plane only when the
    # old and new normals are within 45 degrees. Otherwise keep h.
    plane = np.where(cosine>=np.sqrt(.5),plane,h)
    result = dict(surface=h,plane=plane)
    if body is not None:
        result['smooth'] = dot(reference_surface(pos,*body).reshape(x.shape)-x)
    return result


def moments(t,k,heights,rule):
    """Return a symmetric 3 by 3 shape derivative block on every panel.

    For a unit flux RWG half, J_i=(x-p_i)/(2A), div J_i = 1/A.
    E_n=i div J/k. Both fields use the normalized electric current.
    """
    center = t-t.mean(1,keepdims=True)
    basis = (rule[:,:3]@center)[:,:,None]-center[:,None]
    area = .5*norm(np.cross(center[:,1]-center[:,0],center[:,2]-center[:,0]))
    gram = .25*k*k*(basis@basis.swapaxes(-2,-1))-1.
    blocks = {}
    for label,h in heights.items():
        w = (np.asarray(h)*rule[None,:,3])/(4*np.pi*area[:,None])
        blocks[label] = np.einsum('tq,tqij->tij',w,gram)
    return blocks


def reaction(mapping,x,forms):
    """Bilinear derivatives without conjugation. Bound temporary storage by angle."""
    out = {mode:np.empty((x.shape[1]//2,2,2),complex) for mode in forms}
    for i in range(0,x.shape[1]//2,32):
        u = (mapping@x[:,2*i:2*(i+32)]).reshape(-1,3,x[:,2*i:2*(i+32)].shape[1])
        a = u.reshape(len(u),3,-1,2)
        for mode,ms in forms.items():
            v = (ms@u).reshape(a.shape)
            out[mode][i:i+32] = np.einsum('tina,tinb->nab',a,v)
    return out


def evaluate(p,cad,k_r,x,field,unfold,body=None,order='twelve'):
    rule = quadrature(order)
    t = p.mesh.triangles
    n = normals(t)
    h = displacements(t,cad,rule,body)
    d = {key:float(abs(value).max()) for key,value in h.items()}
    shift = np.array([.36,-.48,.8])
    h['shift'] = (n@shift)[:,None]
    h['scale'] = np.sum(t[:,0]*n,axis=1)[:,None]
    derivatives = reaction(p.electric,x,moments(t,p.k,h,rule))
    exact = 2j*p.k*(k_r@shift)[:,None,None]*field
    error = derivatives.pop('shift')-exact
    delta = float(abs(error).max()/(2*p.k*abs(field).max()))
    out = {}
    for name,a in dict(base=field,**derivatives).items():
        out[name] = unfold(a)[:,[0,1,0,1],[0,1,1,0]]
    return out,d,delta
