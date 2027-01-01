"""Check a labeled cyclic coordinate symmetry before averaging rotated reactions."""
from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

from .topology import check


def _order(faces,labels):
    return np.lexsort((faces[:,2],faces[:,1],faces[:,0],labels))


def invariant(mesh,center,cancel):
    """Require a one-to-one match of vertices *and* labeled triangles.

    Used only for free scalar sheets in a homogeneous exterior.
    The current jump is independent of the winding of a panel.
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
    f = np.sort(mesh.faces,axis=1)
    g = np.sort(image[f],axis=1)
    a = _order(f,mesh.block)
    check(cancel)
    b = _order(g,mesh.block)
    return np.array_equal(f[a],g[b])


def lost(source,working,cancel):
    center = (source.points.max(0)+source.points.min(0))*.5
    if invariant(source,center,cancel) and not invariant(working,center,cancel):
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
