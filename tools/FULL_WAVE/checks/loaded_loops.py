"""Compare charge-free basis choices for a mixed free sheet, down to the static limit."""
from argparse import ArgumentParser
from time import perf_counter,process_time
import numpy as np
from scipy.linalg.lapack import zgetrf,zgecon,zgetrs
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import minimum_spanning_tree

from fullwave import loop_tree as lt
from fullwave.assembly import fluxes,Operator
from fullwave.direct import contract
from fullwave.files import frame
from fullwave.materials import ETA0
from fullwave.screens import loading
from fullwave.topology import index,norm
from orchestration.checks.full_wave.bodies import ball_mesh
from .equations import radial
from .flange import model
from .metrics import report
from .prism_sweeps import pack
from .tensor_cases import directions
from .tensor_reference import R,CENTER,pattern


KINDS = ('sphere','split','fin')
METHODS = ('ordinary','scaled','tree','star','svd')
SIZES = (.09,2.e-6,2.e-10)
RESISTANCE = 2.e6


def truth(ka,ohms,mono=False,degree=8,*,center=CENTER):
    """Free sheet in air. Eliminate the transmitted wave using the Riccati Wronskian."""
    az,el,tx = directions(mono)
    r,h = radial(np.arange(1,degree+1),ka)
    coeff = r**2/(ohms/ETA0+r*h)
    return pattern((coeff[:,1],coeff[:,0]),ka/R,np.repeat(az,len(el)),np.tile(el,len(az)),
                   tx,center=center)


def geometry(name,first=False):
    if name=='fin':
        (t,labels,_),_ = model('sheet',0.,16)
        active = labels==2
        t = t+CENTER
    else:
        t = ball_mesh(R,2)+CENTER
        active = np.ones(len(t),bool)
        if name=='split':
            active = t[:,0,2]+t[:,1,2]+t[:,2,2]>3*CENTER[2]
    # Put loaded panels first by default. The basis for each junction
    # pairs its first incident half with every other half.
    order = np.argsort(active if first else ~active,kind='stable')
    return index(t[order],active[order].astype(int))


def forest(j,mask):
    """Small independent prototype using a dense solve with the reduced incidence matrix."""
    d = sum(j[i::3] for i in range(3)).tocsc()
    d.eliminate_zeros()
    a,b = d.indices.reshape(-1,2).T
    weight = np.maximum(mask[a],mask[b]).astype(float)
    graph = csr_matrix((weight+1.,(a,b)),shape=(len(mask),len(mask)))
    forest = minimum_spanning_tree(graph)
    picked = np.asarray(forest[a,b]).ravel()!=0.
    assert picked.sum()==len(mask)-1
    tree = np.flatnonzero(picked)
    l = np.eye(len(picked))[:,~picked]
    f = d.toarray()[:-1]
    l[tree] = np.rint(np.linalg.solve(f[:,picked],-f[:,~picked]))
    assert not (d@l).any()
    return l,tree


def trial(name,ka,method,ohms):
    az,el,tx = directions(False)
    r,p = frame(np.repeat(az,len(el)),np.tile(el,len(az)))
    inc = frame([tx[0]],[tx[1]])
    mesh = geometry(name,method=='star')
    sheet = np.array([0.,ohms/ETA0])
    k = ka/R
    t = mesh.triangles
    h = float(np.sqrt(norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])).mean()))
    delta = k*h
    mask = mesh.block==1
    start,cpu = perf_counter(),process_time()
    j,_ = fluxes(mesh)
    op = Operator(mesh,j,k)
    v,s = lt.potentials(op,h,1,None)
    mass = loading(mesh,sheet,j,None,None)
    if method in ('tree','star'):
        l,tree = forest(j,mask)
    else:
        l,tree = lt.cycles(j)
        l = l.toarray()
    m = l.shape[1]
    loaded = j[np.repeat(mask,3)]@l
    if method=='svd':
        # Separate the null space before multiplying by the large
        # relative coefficient. The integer incidence provides a gap.
        _,sing,vh = np.linalg.svd(loaded,full_matrices=True)
        rank = np.count_nonzero(sing>1.e-9)
        assert all(sing[:rank]>1.e-5) and all(sing[rank:]<1.e-12)
        l = l@vh.T
        active = np.arange(m)<rank
    else:
        active = np.any(loaded!=0.,axis=0)
    if method!='ordinary':
        l[:,active] *= (1.+abs(ohms)/(ETA0*delta))**(-.5)
    u = np.column_stack([l,delta*np.eye(len(l))[:,tree]])
    z = u.T@v@u
    z[m:,m:] += s[np.ix_(tree,tree)]
    test = u.copy()
    if method=='svd':
        test[:,:m][:,~active] = 0.
    z += (test.T@(mass@test))/delta
    def waves(d,e):
        return lt.projection(mesh,j,k,d,e,csr_matrix(l),tree,h,None)
    b = waves(*inc)
    a,piv,info = zgetrf(z)
    assert info==0
    x,info = zgetrs(a,piv,b)
    assert info==0
    f = (-1j*k*delta/(4*np.pi)*contract(waves(r,p),x,False)).reshape(-1,4)
    wall,ticks = perf_counter()-start,process_time()-cpu
    rcond,info = zgecon(a,np.linalg.norm(z,ord=1))
    assert info==0
    residual = np.linalg.norm(z@x-b)/np.linalg.norm(b)
    report('loaded_loop',start,name=name,ka=ka,method=method,ohms=ohms,wall=wall,cpu_s=ticks,
           n=len(l),delta=delta,loops=m,loaded=int(active.sum()),rcond=rcond,
           residual=residual,values=pack(f))


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('name',choices=KINDS)
    parser.add_argument('ka',type=float)
    parser.add_argument('method',choices=METHODS)
    parser.add_argument('--ohms',type=float,default=RESISTANCE)
    trial(**vars(parser.parse_args()))
