"""Original transverse volume rule, retained for numerical comparisons only."""
import numpy as np

from fullwave.topology import check,signed_volume


def fraction(t, shape, lower, cell, samples, cancel=None):
    """Column integration. Subsample transverse area and integrate height exactly."""
    nx, ny, nz = shape
    flux = np.zeros((nx,ny,nz+1))
    triangles = (t-lower)/cell
    for i, (a,b,c) in enumerate(triangles):
        if i%1024==0:
            check(cancel)
        u,v = b-a,c-a
        det = u[0]*v[1]-u[1]*v[0]
        if abs(det)<1.e-18:
            continue
        lo = np.maximum(0,np.floor(np.minimum(np.minimum(a,b),c)[:2]*samples).astype(int))
        hi = np.minimum(np.array([nx,ny])*samples,np.ceil(np.maximum(np.maximum(a,b),c)[:2]*samples).astype(int))
        if np.any(lo>=hi):
            continue
        ix,iy = np.mgrid[lo[0]:hi[0],lo[1]:hi[1]]
        # A common infinitesimal transverse shift breaks ties at shared CAD edges.
        dx = (ix+.5+1.731e-8)/samples-a[0]
        dy = (iy+.5+2.891e-8)/samples-a[1]
        s = (dx*v[1]-dy*v[0])/det
        q = (dy*u[0]-dx*u[1])/det
        keep = (s>=0)&(q>=0)&(s+q<1)
        if not keep.any():
            continue
        height = np.clip(a[2]+s[keep]*u[2]+q[keep]*v[2],0.,nz)
        k = np.minimum(height.astype(int),nz-1)
        frac = height-k
        x,y = ix[keep]//samples,iy[keep]//samples
        w = np.sign(det)/samples**2
        np.add.at(flux,(x,y,k),w*(1-frac))
        np.add.at(flux,(x,y,k+1),w*frac)
    result = np.cumsum(flux[:,:,::-1],axis=2)[:,:,::-1][:,:,1:]
    if result.min() < -1e-6 or result.max() > 1+1e-6:
        raise ValueError("Inconsistent material fill. Check region orientation and overlapping solids")
    return np.clip(result,0.,1.)


def adaptive(skin,shape,lower,d,samples,cancel,name,info):
    exact = signed_volume(skin)
    for factor in (1,2,4):
        f = fraction(skin,shape,lower,d,samples*factor,cancel)
        if exact>0 and abs(f.sum()*d**3-exact)<=.025*exact:
            return f
    raise ValueError(f"Grid does not resolve volume of {name}. Increase volume_cells")
