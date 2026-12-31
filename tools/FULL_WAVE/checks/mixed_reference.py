"""Independent tiny-mesh Galerkin solution for an exterior made of two laws.

Use the reference electric and curl integrals on a maximal electric
current map. Express the independently enumerated magnetic edge pairs
in this space. Integrate the surface conditions at quadrature samples.
"""
from argparse import ArgumentParser
from time import perf_counter

import numpy as np
from scipy.linalg import solve
from fullwave.assembly import waves
from fullwave.boundary import mixed_surface
from fullwave.direct import solve_blocks
from fullwave.files import frame
from fullwave.symmetry import Symmetry
from fullwave.topology import index
from .dual_reference import curl,unit_normal
from .reference import ETA,incidence,incident,matrix,rules
from .metrics import report,score


def magnetic_map(t,skin,shorted):
    sides = {}
    forbidden = set()
    for i,panel in enumerate(t):
        for j in range(3):
            key = tuple(sorted([tuple(panel[j-1]),tuple(panel[j-2])]))
            if skin[i]:
                sides.setdefault(key,[]).append(3*i+j)
            if shorted[i]:
                forbidden.add(key)
    pairs = [v for key,v in sides.items() if len(v)==2 and key not in forbidden]
    v = np.zeros((3*len(t),len(pairs)))
    for j,(a,b) in enumerate(pairs):
        v[a,j],v[b,j] = 1.,-1.
    return v


def fields(t,impedance,free,k,r,pol,order=6):
    z = np.asarray(impedance)/ETA
    body = ~free & (z!=0.)
    a = incidence(t).toarray()
    m = magnetic_map(t,body,free & (z==0.))
    transform = np.linalg.lstsq(a,m,rcond=None)[0]
    if not np.allclose(a@transform,m):
        raise ValueError('Magnetic basis could not be embedded in the electric space')
    normal,area = unit_normal(t)
    q,w = rules(3)
    p = (q@t)[:,:,None,:]-t[:,None,:,:]
    def lift(b):
        return np.einsum('bqai,ban->bqni',p,b.reshape(len(t),3,-1))
    j,mvec = lift(a),lift(m)
    def local(u,v,weight):
        return np.einsum('bqni,bqmi,b,q->nm',u,v,.25*weight/area,w,optimize=True)
    # Interface loads, including the cross term, directly integrated
    # without using the production analytic triangle mass formula.
    zj = np.where(free,z,0.)
    zm = np.zeros_like(z)
    c = np.zeros_like(z)
    inside = z[body]+.25*abs(z[body])
    denominator = z[body]+inside
    zj[body] = inside*z[body]/denominator
    zm[body] = -1./denominator
    c[body] = .5-inside/denominator
    e = matrix(t,k,order=order,far=order)
    x = curl(t,k,order)@transform+local(j,np.cross(normal[:,None,None,:],mvec),c)
    s = np.block([[e+local(j,j,zj),x],[x.T,-transform.T@e@transform+local(mvec,mvec,zm)]])
    d,polar = np.repeat(r,2,axis=0),pol.reshape(-1,3)
    b = np.vstack([a.T@incident(t,k,d,polar,n=order),
                   -m.T@incident(t,k,d,np.cross(polar,d),n=order)])
    current = solve(s,b)
    return -1j*k/(4*np.pi)*np.einsum('nli,nlj->lij',b.reshape(len(s),-1,2),current.reshape(len(s),-1,2))


def sample(seed,perfect,patch,order,show=True):
    rng = np.random.default_rng(seed)
    v = np.array([[0.,0.,0.],[1.,0.,0.],[.1,.8,0.],[.3,.25,.82],
                  [.15,-.62,.07],[.75,-.66,.19]])
    v += .07*rng.normal(size=v.shape)
    v *= .075
    f = np.array([[0,2,1],[0,1,3],[1,2,3],[2,0,3],[0,1,4],[4,1,5]])
    perm = rng.permutation(len(f))
    ids = np.array([0,0,2 if patch else 0,0,1,1])[perm]
    t = v[f[perm]]
    values = np.array([rng.uniform(25.,180.)+1j*rng.uniform(-80.,130.),
                       0. if perfect else rng.uniform(20.,200.)+1j*rng.uniform(-30.,90.),0.])
    free = np.array([False,True,False])
    k = 13.
    r,pol = frame(rng.uniform(-180.,180.,13),rng.uniform(-70.,70.,13))
    tic = perf_counter()
    truth = fields(t,values[ids],free[ids],k,r,pol,order)
    reference = perf_counter()-tic
    start = perf_counter()
    mesh = index(t,ids)
    op,j,m,parts = mixed_surface(mesh,Symmetry(np.zeros(3)),k,values/ETA,free,True,None)
    rhs,recv = waves(mesh,j,k,r,pol,magnetic=m,threads=1)
    result = solve_blocks(op,parts,rhs,recv,threads=1)
    errors = score(result,truth)
    if show:
        report('mixed_galerkin',start,reference_s=reference,seed=seed,order=order,dof=op.size,
               shorted=perfect,patch=patch,values=list(map(str,values)),**errors)
    return errors


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--seeds',nargs='+',type=int,default=[405,716,987])
    p.add_argument('--order',type=int,default=7)
    args = p.parse_args()
    for seed in args.seeds:
        for perfect in (False,True):
            for patch in (False,True):
                sample(seed,perfect,patch,args.order)
