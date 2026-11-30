"""Equivalent-surface loading and matched-direction radiation for a five-point grid."""
import numpy as np
from scipy import linalg, sparse


def build(air, x, y, h, outer, points, waves, compress):
    chi = ((x >= outer[:,0].min()-3*h) & (x <= outer[:,0].max()+3*h) &
           (y >= outer[:,1].min()-3*h) & (y <= outer[:,1].max()+3*h)).astype(float).ravel()
    diag=sparse.diags(chi)
    comm=(air@diag-diag@air).tocsr()
    comm.eliminate_zeros()
    rows=np.flatnonzero(np.diff(comm.indptr))
    assert np.array_equal(rows,np.unique(comm.indices))
    plane=np.exp(1j*points[rows]@waves.T)
    b=comm[rows][:,rows]@plane
    background=np.sum(chi[rows,None]*plane*b,axis=0)
    if compress:
        # Compress only the prescribed surface loads. Verify every discarded
        # column norm across angles independently of far-field agreement.
        u,s,vh=linalg.svd(b,full_matrices=False)
        energy=np.cumsum(s[::-1]**2)[::-1]
        ranks=np.flatnonzero(energy < (1e-12*np.min(np.linalg.norm(b,axis=0)))**2)
        rank=int(ranks[0]) if ranks.size else len(s)
        basis=u[:,:rank]
        coefficients=s[:rank,None]*vh[:rank]
        defect=float(np.max(np.linalg.norm(b-basis@coefficients,axis=0)/np.linalg.norm(b,axis=0)))
    else:
        basis=b
        coefficients=None
        defect=0.
    return rows,b,basis,coefficients,background,defect,chi


def project(system, lu, schedule):
    rows,b,basis,coeff,bg,defect,_=schedule
    response=np.empty_like(basis)
    residual=0.
    for first in range(0,basis.shape[1],12):
        j=slice(first,first+12)
        rhs=np.zeros((system.shape[0],basis[:,j].shape[1]),complex,order='F')
        rhs[rows]=basis[:,j]
        vectors=lu.solve(rhs)
        residual=max(residual,np.linalg.norm(system@vectors-rhs)/np.linalg.norm(rhs))
        response[:,j]=vectors[rows]
    if coeff is not None:
        response=response@coeff
    # No conjugation: reciprocal measured directions in the free-space lattice.
    return np.sum(b*response,axis=0)-bg, residual
