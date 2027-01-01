"""The PEC translation identity in all three Cartesian directions."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time

import numpy as np

from fullwave.topology import normals,norm
from .shape_cases import run,CASES,SETTINGS
from .metrics import report


def gram(t,k):
    """Quadratic form for a constant normal velocity on each panel."""
    b = t-t.mean(1,keepdims=True)
    area = .5*norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    variance = np.sum(b*b,axis=(1,2))/12.
    moments = b@b.swapaxes(1,2)+variance[:,None,None]
    return ((k*k*.25)*moments-1.)/(4*np.pi*area[:,None,None])


def derivative(t,k,mapping,x):
    """Translation derivative divided by 2jk. Order is axis, look, receive, send."""
    n,blocks = normals(t),gram(t,k)
    assert x.shape[1]%2==0
    output = np.empty((3,x.shape[1]//2,2,2),complex)
    for pos in range(0,x.shape[1]//2,24):
        s = x[:,2*pos:2*(pos+24)]
        u = (mapping@s).reshape(-1,3,s.shape[1])
        a = u.reshape(len(t),3,-1,2)
        b = (blocks@u).reshape(a.shape)
        pair = np.einsum('tina,tinb->tnab',a,b)
        output[:,pos:pos+24] = (n.T@pair.reshape(len(t),-1)).reshape(3,-1,2,2)
    return output/(2j*k)


def result(p,r,base,x,unfold,truth,az,el,start,work,begin,after,common):
    g = derivative(p.mesh.triangles,p.k,p.electric,x)
    parallel = np.einsum('id,diab->iab',r,g)
    components = g-r.T[:,:,None,None]*base
    def channels(z):
        return unfold(z)[:,[0,1,0,1],[0,1,1,0]]
    f = channels(base)
    # The lengths of vectors are unchanged by rotations or reflections.
    # Undo the polarization transformations before computing the norm.
    change = channels(parallel)-f
    lengths = np.linalg.norm(np.stack([channels(a) for a in components]),axis=0)
    extra = perf_counter()-after
    assert np.all(abs(change)<=lengths+1.e-12*abs(f).max())
    path = Path('scratch')/('translation-'+common['label']+'.npz')
    np.savez(path,az=az,el=el,reference=truth,field=f,change=change,vector=lengths)
    report('rigid',start,**common,solve_s=after-begin,test_s=extra,cpu_s=process_time()-work,
           directions=len(r),max_vector=float(lengths.max()/abs(f).max()),
           max_parallel=float(abs(change).max()/abs(f).max()))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CASES)
    p.add_argument('ghz',type=float)
    p.add_argument('size',choices=SETTINGS)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()),observer=result)
