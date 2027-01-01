"""Conforming Maxwell wedges for a physical shell backed by a conductor.

A stack uses a common, oriented triangular mesh. Each adjacent pair of
surfaces spans one layer of covariant edge elements. Number all exterior
edges first. Removing the bottom tangential traces imposes a PEC core.
"""
from dataclasses import dataclass
from time import perf_counter

import numpy as np
from scipy.sparse import coo_matrix
from scipy.linalg import lu_factor,lu_solve

from fullwave.assembly import fluxes,quadrature,waves
from fullwave.direct import contract
from fullwave.files import frame
from fullwave.topology import Mesh,orient,signed_volume,norm
from .edge_fem import exterior,reduce


G = np.array([[-1.,-1.,0.],[1.,0.,0.],[0.,1.,0.]])
T = np.array([0.,0.,1.])
J,K = [1,2,0],[2,0,1]


@dataclass
class Shell:
    boundary: Mesh
    flux: object
    x: np.ndarray
    volume: float

    @property
    def m(self):
        return self.flux.shape[1]

    @property
    def layers(self):
        return len(self.x)-1

    @property
    def unknowns(self):
        return self.layers*(self.m+len(self.boundary.points))


def shell(x,faces):
    x = np.asarray(x,float)
    if x.ndim!=3 or len(x)<2 or x.shape[-1]!=3 or not np.isfinite(x).all():
        raise ValueError('Give a conductor skin followed by a matching mesh at each height')
    b = Mesh(x[-1],np.array(faces,int,copy=True),np.zeros(len(faces),int))
    _,closed = orient(b)
    if not closed.all() or len(closed)!=1:
        raise ValueError('Wedge test needs one closed exterior')
    flux,_ = fluxes(b)
    if not np.all(np.diff(flux.indptr)==1):
        raise ValueError('Prisms need two faces per boundary edge')
    v = signed_volume(b.triangles)-signed_volume(x[0,b.faces])
    return Shell(b,flux,x,float(v))


def reference(l,w):
    """Tangential Whitney traces and normal linear nodal functions on the unit wedge."""
    h = l[J,None]*G[K]-l[K,None]*G[J]
    c = 2.*np.cross(G[J],G[K])
    spin = np.cross(T,h)
    return (np.vstack([(1.-w)*h,w*h,l[:,None]*T]),
            np.vstack([(1.-w)*c-spin,w*c+spin,np.cross(G,T)]))


def check_jacobian(bottom,delta):
    """The reference determinant is affine in triangle coordinates and quadratic in height."""
    u,v = bottom[:,1]-bottom[:,0],bottom[:,2]-bottom[:,0]
    a,b = delta[:,1]-delta[:,0],delta[:,2]-delta[:,0]
    def component(x):
        return np.sum(delta*x[:,None,:],axis=2)
    c0,c1,c2 = component(np.cross(u,v)),component(np.cross(a,v)+np.cross(u,b)),component(np.cross(a,b))
    pivot = np.zeros_like(c0)
    np.divide(-.5*c1,c2,where=c2>0.,out=pivot)
    pivot = np.clip(pivot,0.,1.)
    lo = np.minimum(c0,c0+c1+c2)
    lo = np.minimum(lo,c0+pivot*(c1+pivot*c2))
    scale = norm(u)*norm(v)*np.max(norm(delta),axis=1)
    if (lo<=1.e-11*scale[:,None]).any():
        raise ValueError('Layer prism turns inside out or degenerates')
    return float(lo.min())


def element(bottom,top,k,eps,mu,order):
    delta = top-bottom
    detmin = check_jacobian(bottom,delta)
    local = np.zeros((len(top),9,9),complex)
    volume = 0.
    grid,weights = np.polynomial.legendre.leggauss(order)
    for w,weight in zip((grid+1.)*.5,weights*.5):
        t = bottom+w*delta
        jac = np.empty_like(t)
        jac[:,:2] = t[:,1:]-t[:,:1]
        for site in quadrature('six'):
            l = site[:3]
            jac[:,2] = l@delta
            det = np.linalg.det(jac)
            if not (det>0.).all():
                raise ValueError('Inverted prism')
            mass,curl = reference(l,w)
            # jac has covariant vectors in its rows. Contravariant
            # curls therefore use the matrix without transposing it.
            e = mass@np.linalg.inv(jac).transpose(0,2,1)
            h = (curl@jac)/det[:,None,None]
            weight3 = .5*site[3]*weight*det
            volume += weight3.sum()
            local += weight3[:,None,None]*((h@h.transpose(0,2,1))/mu-k*k*eps*(e@e.transpose(0,2,1)))
    return local,volume,detmin


def assemble(dom,k,media,order=3,*,batch=4096,base=None):
    if len(media)!=dom.layers:
        raise ValueError('Provide one epsilon and mu pair per prism layer')
    m,n = dom.m,len(dom.boundary.points)
    edge = dom.flux.indices.reshape(-1,3)
    signs = dom.flux.data.reshape(-1,3)
    v = 0.
    a = None
    minimum = np.inf
    for i,(eps,mu) in enumerate(media):
        skip = 0 if i else 3
        height = dom.layers-1-i
        for start in range(0,len(edge),batch):
            sl = slice(start,start+batch)
            f = dom.boundary.faces[sl]
            d = np.column_stack([edge[sl]+(height+1)*m,edge[sl]+height*m,f+dom.layers*m+i*n])[:,skip:]
            sign = np.column_stack([signs[sl],signs[sl],np.ones_like(f)])[:,skip:]
            args = dom.x[i,f],dom.x[i+1,f],k,eps,mu,order
            if not i and base is not None:
                local,volume,dmin = base(sl,*args)
            else:
                local,volume,dmin = element(*args)
            v += volume
            minimum = min(minimum,dmin)
            local = local[:,skip:,skip:]*sign[:,:,None]*sign[:,None,:]
            ii = np.broadcast_to(d[:,:,None],local.shape)
            jj = np.broadcast_to(d[:,None,:],local.shape)
            z = coo_matrix((local.ravel(),(ii.ravel(),jj.ravel())),shape=(dom.unknowns,)*2).tocsc()
            a = z if a is None else a+z
    if not np.isclose(v,dom.volume,rtol=2.e-9,atol=0.):
        raise ValueError('Prism volume differs from enclosed shell volume')
    return a,dict(volume_m3=dom.volume,integrated_m3=float(v),min_det=float(minimum),
                  nnz=int(a.nnz),cells=len(edge)*dom.layers,private=dom.unknowns-m)


def trace(z,mesh,j,u,k,az,el,tx,threads):
    r,p = frame(az,el)
    w = waves(mesh,j,k,r,p,magnetic=u,threads=threads)[0]
    b = w if tx is None else waves(mesh,j,k,*frame(*tx),magnetic=u,threads=threads)[0]
    fac = lu_factor(np.asfortranarray(z),overwrite_a=False,check_finite=False)
    x = lu_solve(fac,b,check_finite=False)
    out = (-1j*k/(4.*np.pi))*contract(w,x,tx is None)
    return out.reshape(-1,4)[:,[0,3,1,2]],x,b


def solve(dom,k,media,az,el,tx=None,*,threads=4,panel=96,order=3):
    """Eliminate private edges with sparse LU and substitute into every equation."""
    t = perf_counter()
    a,data = assemble(dom,k,media,order)
    local = perf_counter()
    m = dom.m
    schur,fac = reduce(a,m,panel)
    condensed = perf_counter()
    z,j,u = exterior(dom,k,threads)
    boundary = perf_counter()
    z[m:,m:] += (1j/k)*schur
    out,x,b = trace(z,dom.boundary,j,u,k,az,el,tx,threads)
    solution = perf_counter()
    asymmetry = np.linalg.norm(z-z.T)/np.linalg.norm(z)
    z[m:,m:] -= (1j/k)*schur
    e = np.vstack([x[m:],fac.solve(np.asfortranarray(-(a[m:,:m]@x[m:])))])
    defect = (1j/k)*(a@e)
    top = z@x-b
    top[m:] += defect[:m]
    residual = np.linalg.norm(np.vstack([top,defect[m:]]),axis=0)/np.linalg.norm(b,axis=0)
    if not np.isfinite(residual).all() or residual.max()>1.e-7:
        raise ValueError('Failed a full prism residual')
    data.update(dof=m+dom.unknowns,dense=2*m,fill=int(fac.nnz),residual=float(residual.max()),
                asymmetry=float(asymmetry),local_s=local-t,condense_s=condensed-local,
                boundary_s=boundary-condensed,solution_s=solution-boundary,check_s=perf_counter()-solution)
    return out,data


def surfaces(dom,k,media,az,el,tx=None,*,threads=4):
    """Independent transmission formulation on exactly the same interfaces."""
    from fullwave.regions import transmission_system
    from fullwave.symmetry import Symmetry
    start = perf_counter()
    x = dom.x
    n = x.shape[1]
    f = dom.boundary.faces
    interfaces = np.vstack([f+i*n for i in range(len(x))])
    mesh = Mesh(x.reshape(-1,3),interfaces,np.repeat(np.arange(len(x)),len(f)))
    names = ['pec']+[f'm{i}' for i in range(len(media))]+['air']
    pairs = list(zip(names,names[1:]))
    props = dict(zip(names[1:-1],media),air=(1.,1.))
    op,j,u,_ = transmission_system(mesh,Symmetry(np.zeros(3)),k,pairs,props,True,None)
    for medium in op.ops:
        medium.par[15] = 1.
    z = op.submatrix(np.arange(op.size),threads=threads)
    done = perf_counter()
    out,x,b = trace(z,mesh,j,u,k,az,el,tx,threads)
    end = perf_counter()
    residual = np.linalg.norm(z@x-b,axis=0)/np.linalg.norm(b,axis=0)
    if not np.isfinite(residual).all() or residual.max()>1.e-7:
        raise ValueError('Failed a surface residual')
    return out,dict(volume_m3=dom.volume,dof=op.size,dense=op.size,residual=float(residual.max()),
                    boundary_s=done-start,solution_s=end-done,check_s=perf_counter()-end)

