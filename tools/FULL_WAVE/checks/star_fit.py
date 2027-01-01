"""Recover a local smooth graph from the one-ring vertices of each hit face."""
from __future__ import annotations

import numpy as np
from scipy.sparse import csr_matrix

from fullwave.native import project
from fullwave.topology import index,norm,unit,normals


def neighbors(f,selected):
    a = csr_matrix((np.ones(f.size,bool),f.ravel(),np.arange(0,f.size+1,3)))
    return (a[selected]@a.T)@a


def fit(cad,i):
    """Quadratic graph in the local frame of each face. Monitor the least squares fit."""
    mesh = index(cad,weld=0.)
    assert np.array_equal(mesh.triangles,cad)
    t = cad[i]
    n = normals(t)
    u = unit(t[:,1]-t[:,0])
    frame = np.stack([u,np.cross(n,u),n],axis=2)
    v = neighbors(mesh.faces,i)
    # Use the connected patch. A distance search could include the opposite wall.
    count = np.diff(v.indptr)
    assert count.min()>=6 and count.max()<64
    j = np.arange(count.max())[None,:]
    ids = v.indices[v.indptr[:-1,None]+np.minimum(j,count[:,None]-1)]
    active = j<count[:,None]
    center = t.mean(1)
    z = (mesh.points[ids]-center[:,None])@frame
    h = norm(z).max(1)
    x,y,w = (z/h[:,None,None]).transpose(2,0,1)
    a = np.stack([np.ones_like(x),x,y,x*x,x*y,y*y],axis=2)
    weight = active/np.sqrt(.06+x*x+y*y)
    left,s,right = np.linalg.svd(a*weight[:,:,None],full_matrices=False)
    ratio = s[:,-1]/s[:,0]
    assert ratio.min()>1.e-6
    d = np.einsum('nmk,nm->nk',left,w*weight)/s
    q = np.einsum('nij,ni->nj',right,d)
    residual = np.abs(np.einsum('nmk,nk->nm',a,q)-w)*active
    audit = dict(low_singular=float(ratio.min()),worst_fit=float(residual.max()))
    return center,frame,h,q,audit


def patch(x,n,center,frame,h,q):
    """Signed motion to tangent, normal and projected trace-free curvature 2S − tr(S) I."""
    u = np.einsum('ni,nij->nj',(x-center)/h[:,None],frame)
    a,b,w = u.T
    z = q[:,0]+a*(q[:,1]+q[:,3]*a+q[:,4]*b)+b*(q[:,2]+q[:,5]*b)
    da = q[:,1]+2*q[:,3]*a+q[:,4]*b
    db = q[:,2]+2*q[:,5]*b+q[:,4]*a
    normal = frame[:,:,2]-frame[:,:,0]*da[:,None]-frame[:,:,1]*db[:,None]
    length = norm(normal)
    normal /= length[:,None]
    tilt = (normal*n).sum(1)
    # The CAD orientation need not agree with the outer normal.
    step = h*(z-w)*tilt/length
    normal *= np.sign(tilt)[:,None]
    tangents = frame[:,:,:2]
    plane = np.eye(3)-normal[:,:,None]*normal[:,None,:]
    jac = plane@tangents
    m = -np.stack([2*q[:,3],q[:,4],q[:,4],2*q[:,5]],1).reshape(-1,2,2)
    m *= (np.sign(tilt)/(h*length))[:,None,None]
    s = jac@m@jac.swapaxes(-1,-2)
    shear = 2*s-np.trace(s,axis1=1,axis2=2)[:,None,None]*plane
    return step,normal,shear


def project_patch(cad,x,n):
    close,hit = project(cad,x)
    assert hit.min()>=0
    ids,idx = np.unique(hit,return_inverse=True)
    origin,axes,h,q,audit = fit(cad,ids)
    idx = idx.ravel()
    patch_h,nu,shear = patch(x,n,origin[idx],axes[idx],h[idx],q[idx])
    audit['min_cos'] = float((nu*n).sum(1).min())
    return ((close-x)*n).sum(1),patch_h,shear,audit


def contribution(t,k,z,rule,shear,height):
    """Curvature term for a uniform normalized scalar impedance."""
    x = rule[:,:3]@t
    basis = x[:,:,None]-t[:,None]
    area = .5*norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    m = basis@shear@basis.swapaxes(-1,-2)
    w = height*rule[None,:,3]/(16*np.pi*area[:,None])
    return 1j*k*z*np.einsum('tqij,tq->tij',m,w)
