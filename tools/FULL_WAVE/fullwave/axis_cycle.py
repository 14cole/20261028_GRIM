"""Check a labeled cyclic coordinate symmetry before averaging rotated reactions."""
from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

from .topology import check


def _order(faces,labels):
    return np.lexsort((faces[:,2],faces[:,1],faces[:,0],labels))


def invariant(mesh,center,cancel,*,oriented=False):
    """Require a one-to-one match of vertices *and* labeled triangles.

    A free scalar sheet is independent of the winding of a panel.
    At a material interface, a proper rotation must preserve winding
    as well as the labels that select the minus and plus media.
    """
    xyz = mesh.points-center
    tol = 256.*np.finfo(float).eps*mesh.size
    if np.ptp(np.ptp(xyz,axis=0))>2.*tol:
        return False
    check(cancel)
    tree = cKDTree(xyz)
    image = np.empty(len(xyz),np.intp)
    for j in range(0,len(xyz),32768):
        check(cancel)
        sl = slice(j,j+32768)
        d,image[sl] = tree.query(np.roll(xyz[sl],1,axis=1))
        if np.max(d)>tol:
            return False
    if not np.all(np.bincount(image,minlength=len(xyz))==1):
        return False
    check(cancel)
    def canonical(f):
        if not oriented:
            return np.sort(f,axis=1)
        # The cyclic permutation beginning at the smallest index is
        # unique. Reversing the winding swaps its last two vertices.
        first = np.argmin(f,axis=1)
        return np.take_along_axis(f,(first[:,None]+np.arange(3))%3,axis=1)
    f = canonical(mesh.faces)
    g = canonical(image[mesh.faces])
    a = _order(f,mesh.block)
    check(cancel)
    b = _order(g,mesh.block)
    return np.array_equal(f[a],g[b])


def lost(source,working,cancel,*,oriented=False):
    center = (source.points.max(0)+source.points.min(0))*.5
    if (invariant(source,center,cancel,oriented=oriented) and
            not invariant(working,center,cancel,oriented=oriented)):
        return center
    return None


def turn(x,index):
    return np.roll(x,index,axis=-1) if index else x


def phase(look,index,center,k):
    """Undo the translation incurred by rotating a frame around the origin."""
    return np.exp(1j*k*((look-turn(look,index))@center))


def describe(original,average,state,alerts):
    """Compare one frame with the projected field, preserving the worst affected channel."""
    from .refinement import compare_samples,MAIN,WEAK
    # Reaction matrices are in row-major VV,VH,HV,HH order here.
    x,y = (a.reshape(-1,4) for a in (original,average))
    diff = compare_samples(y,x)
    active = np.maximum(abs(x),abs(y))>diff.peak*1.e-12
    changed = active & (diff.relative>np.where(diff.main,MAIN,WEAK))
    state.update(main_changed=int((changed&diff.main).sum()),
                 weak_changed=int((changed&~diff.main).sum()),
                 relative_to_peak=float(abs(y-x).max()/max(diff.peak,1.e-300)))
    if changed.any():
        i,j = np.unravel_index(np.where(changed,abs(diff.db),-1.).argmax(),x.shape)
        state['worst'] = dict(look_index=int(i),channel=('VV','VH','HV','HH')[j],
                              difference_m=float(abs(y[i,j]-x[i,j])),change_dB=float(diff.db[i,j]))
        alerts.append(f"Averaging exact rotations of the input changed {changed.sum()} samples "
                      "beyond the local thresholds. Check weak returns with a finer mesh")


class Frames:
    """Store incident right-hand sides and stream rotated receive reactions."""

    def __init__(self,inc,waves,k,n,cycle):
        self.width = len(inc[0])*2
        self.count = cycle['frames'] if cycle else 1
        self.center = np.array(cycle['working_center_m']) if cycle else None
        self.look = inc[0]
        self.k = k
        self.waves = waves
        if not cycle:
            self.rhs = waves(*inc)
        else:
            self.rhs = np.empty((n,self.width*self.count),complex,order='F')
            for i in range(self.count):
                self.rhs[:,i*self.width:(i+1)*self.width] = waves(*(turn(a,i) for a in inc))

    def first(self,x):
        """Currents and incident phases for the first V and H illuminations."""
        if self.count==1:
            return x[:,:2],None
        columns = [x[:,i*self.width:i*self.width+2] for i in range(self.count)]
        phases = [phase(self.look[0],i,self.center,self.k) for i in range(self.count)]
        return np.hstack(columns),phases

    def response(self,d,e,x,factor,*,paired=False,first=False):
        """Return both the averaged field and the identity rotation.

        For the power audit x already contains only the two columns per
        frame from first(). A transparent companion may have been removed.
        """
        from .direct import contract
        width = 2 if first else self.width
        def one(i):
            sl = slice(i*width,(i+1)*width)
            rx = self.rhs[:,sl] if paired else self.waves(turn(d,i),turn(e,i))
            return factor*contract(rx,x[:,sl],paired)
        original = one(0)
        if self.count==1:
            return original,None
        look = d+(self.look[:1] if first else self.look)
        total = original.copy()
        for i in range(1,self.count):
            total += one(i)*phase(look,i,self.center,self.k)[:,None,None]
        total /= self.count
        return total,original
