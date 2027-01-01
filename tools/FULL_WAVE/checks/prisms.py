"""Explicit elimination and full transmission controls for the prism element."""
from time import perf_counter

import numpy as np
from scipy.linalg import lu_factor,lu_solve

from fullwave.assembly import waves
from fullwave.direct import contract
from fullwave.files import frame
from fullwave.topology import Mesh
from fullwave.prisms import G,T,J,K,assemble,element,shell,reference,check_jacobian
from .edge_fem import exterior,reduce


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

