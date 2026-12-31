"""Independent point-dipole fields tested against the conductor RWGs."""
from time import perf_counter
import numpy as np
from scipy.sparse import csr_matrix
from fullwave.topology import prepare_pec
from fullwave.assembly import fluxes
from fullwave.interior import field_matrix
from orchestration.checks.full_wave.bodies import box
from .metrics import report


def direct(t,j,points,k,order):
    # Source densities are p and q times volume. Differentiate G
    # directly in Cartesian coordinates, with no source moments.
    g,w = np.polynomial.legendre.leggauss(order)
    u,v = np.meshgrid(.5+.5*g,.5+.5*g)
    basis = np.stack([1-u,u*(1-v),u*v],axis=-1)
    x = basis.reshape(-1,3)@t
    # On a triangle integrate f=(x-vertex)/(2*area). The map
    # determinant is 2*area*u, with another 1/4 from the two intervals.
    test = (x[:,:,None]-t[:,None])*((w[:,None]*w*u/4).ravel()[None,:,None,None])
    a,b = [],[]
    for point in points:
        delta = x-point
        r = np.linalg.norm(delta,axis=-1)
        n = delta/r[:,:,None]
        green = np.exp(-1j*k*r)/(4*np.pi*r)
        gp = -(1j*k+1/r)*green
        gpp = -k*k*green-2*gp/r
        radial = (gpp-gp/r)[:,:,None,None]*n[:,:,:,None]*n[:,:,None,:]
        tensor = (k*k*green+gp/r)[:,:,None,None]*np.eye(3)+radial
        de = np.einsum('tqai,tqij->taj',test,tensor)
        db = -1j*k*np.sum(np.cross(test,(n*gp[:,:,None])[:,:,None,:]),axis=1)
        a.append(j.T@de.reshape(-1,3))
        b.append(j.T@db.reshape(-1,3))
    return np.column_stack(a),np.column_stack(b)


def compare():
    m = prepare_pec(box([-.03,-.035,-.028],[.03,.035,.028]))
    j = fluxes(m)[0]
    k = 9.3
    samples = np.array([[.045,.008,.012],[.071,.013,-.045],
                        [.18,.21,.071],[-.31,-.04,-.11],[.12,-.1,.071]])
    start = perf_counter()
    reference = direct(m.triangles,j,samples,k,64)
    coarse = direct(m.triangles,j,samples,k,36)
    e = field_matrix(m,j,None,k,samples)
    h = field_matrix(m,csr_matrix(j.shape),-j,k,samples)
    near = np.linalg.norm(samples,axis=1)<.16
    error = []
    for name,v,ctrl,ref in zip(('p','q'),(1j*k*e.T,-1j*k*h.T),coarse,reference):
        for location,which in (('close',near),('separated',~near)):
            use = np.repeat(which,3)
            def rel(x):
                return float(np.linalg.norm((x-ref)[:,use])/np.linalg.norm(ref[:,use]))
            error.append(dict(density=name,location=location,gauss_check=rel(ctrl),relative=rel(v)))
    report('hybrid_link',start,k=k,triangles=len(m.faces),dof=j.shape[1],
           points=len(samples),error=error)


if __name__=='__main__':
    compare()
