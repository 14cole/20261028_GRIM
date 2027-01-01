"""Numerically stable working frame for surfaces with scalar material laws."""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from .topology import norm


def _first_max(x):
    """Break near-ties by input vertex order, independent of coordinate sorting."""
    m = float(x.max())
    return int(np.argmax(x>=m*(1.-1.e-10)))


def _intrinsic(p):
    """Two long independent edges and an orientation fixed by the solid."""
    x = p-p[0]
    a = x[_first_max(norm(x))]
    a = a/np.linalg.norm(a)
    y = x-(x@a)[:,None]*a
    b = y[_first_max(norm(y))]
    if np.linalg.norm(b)<=norm(x).max()*1.e-13:
        raise ValueError("The mesh is indistinguishable from a line")
    b = b/np.linalg.norm(b)
    c = np.cross(a,b)
    z = x@c
    if z[_first_max(abs(z))]<0:
        c = -c
    return np.column_stack((a,b,c))


def _principal(t,a):
    """Inertia from surface integrals, insensitive to a CAD quad's diagonal."""
    weight = a/a.sum()
    center = np.einsum('i,ij->j',weight,t.mean(1))
    x = t-center
    s = x.sum(1)
    cov = np.einsum('i,ijk,ijl->kl',weight,x,x)+np.einsum('i,ij,ik->jk',weight,s,s)
    w,axes = np.linalg.eigh(cov)
    # If the input is already aligned keep its order and orientation.
    aligned = abs(cov-np.diag(cov.diagonal())).max()<w[-1]*2.e-10
    repeat = np.diff(w)<w[-1]*2.e-7
    if np.all(repeat):
        # Recover axes of a rotated orthogonal box. An isotropic point
        # distribution otherwise has no preferred principal direction.
        n = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])/a[:,None]
        u = n[0]
        other = np.flatnonzero(abs(n@u)<1.e-10)
        if len(other) and not np.all(np.max(abs(n),1)>1.-1.e-12):
            v = n[other[0]]
            frame = np.column_stack([u,v,np.cross(u,v)])
            if np.all(np.max(abs(n@frame),1)>1.-1.e-12):
                return frame
        return np.eye(3)
    if np.any(repeat):
        # A disk, long cylinder or four fins give a repeated eigenvalue.
        # A fourth moment recovers the fin planes in the transverse plane.
        j = int(np.argmax(repeat))
        u,v = axes[:,j],axes[:,j+1]
        from .assembly import quadrature
        def moment(degree):
            rule = quadrature('six' if degree==4 else 'twelve')
            phase = 0j
            scale = 0.
            for i in range(0,len(t),4096):
                part = slice(i,i+4096)
                z = (x[part]@u)+1j*(x[part]@v)
                harmonic = (z@rule[:,:3].T)**degree
                phase += weight[part]@(harmonic@rule[:,3])
                scale += weight[part]@(abs(harmonic)@rule[:,3])
            return phase,scale
        phase,scale = moment(4)
        if abs(phase)>scale*1.e-6:
            angle = np.angle(phase)/4
            u1 = np.cos(angle)*u+np.sin(angle)*v
            v1 = np.cos(angle)*v-np.sin(angle)*u
            if aligned and (max(abs(u1))>1.-1.e-13 or max(abs(u1+v1))>np.sqrt(2.)-1.e-12):
                return np.eye(3)
            axes[:,j],axes[:,j+1] = u1,v1
        else:
            # With three or six lobes the fourth moment vanishes. One of
            # the orthogonal axes from the sixth moment can still be a
            # mirror normal. Favor a horizontal one when several qualify.
            # This is only a proposal. detect() checks actual triangles.
            phase,scale = moment(6)
            if abs(phase)>scale*1.e-6:
                angles = np.angle(phase)/6+np.arange(6)*np.pi/6
                other = np.cross(u,v)
                horizontal = np.cross([0.,0.,1.],other)
                if np.linalg.norm(horizontal)<1.e-8:
                    horizontal = np.array([1.,0.,0.])
                angle = angles[np.argmax(abs(np.cos(angles)*(horizontal@u)+np.sin(angles)*(horizontal@v)))]
                axes[:,j],axes[:,j+1] = np.cos(angle)*u+np.sin(angle)*v,np.cos(angle)*v-np.sin(angle)*u
            elif aligned:
                return np.eye(3)
    elif aligned:
        return np.eye(3)
    for j in range(3):
        d = x.reshape(-1,3)@axes[:,j]
        if d[_first_max(abs(d))]<0:
            axes[:,j] *= -1
    return axes


@dataclass
class LocalFrame:
    origin: np.ndarray
    axes: np.ndarray
    quantization: float

    def apply(self,r,pol):
        return r@self.axes,pol@self.axes

    def describe(self,record):
        record['working_origin_m'] = self.origin.tolist()
        record['working_axes'] = self.axes.tolist()
        record['coordinate_rounding_m'] = self.quantization
        geometry = record.get('geometry_change')
        if geometry:
            for direction in ('input_to_mesh','mesh_to_input'):
                row = geometry[direction]
                for key in ('source_m','closest_m'):
                    row[key] = (self.axes@row[key]+self.origin).tolist()
        power = record.get('power_check')
        if power is not None:
            power['direction'] = (self.axes@power['direction']).tolist()
            power['basis'] = (np.asarray(power['basis'])@self.axes.T).tolist()
        interior = record.get('interior')
        if interior and interior['worst_point_m'] is not None:
            site = self.axes@interior['worst_point_m']+self.origin
            interior['worst_point_m'] = site.tolist()
            interior['worst_direction'] = (self.axes@interior['worst_direction']).tolist()


def align(t,options):
    """Center scalar surface geometry and stabilize meshing ties below weld scale."""
    if t.ndim!=3 or t.shape[1:]!=(3,3) or not len(t) or not np.isfinite(t).all():
        raise ValueError("Expected finite triangles of shape (count, 3, 3)")
    p = t.reshape(-1,3)
    size = float(np.ptp(p,axis=0).max())
    if not size>0 or not np.isfinite(size):
        raise ValueError("The mesh has no finite extent")
    if np.max(abs(p))*np.finfo(float).eps>size*1.e-9:
        raise ValueError("The origin is too distant to resolve the mesh. Recenter the coordinates")
    if not options.align:
        return t,None
    a = norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    if np.any(a<=size**2*1.e-18):
        raise ValueError("Zero-area triangle. Remove collapsed faces")
    offset = (p.min(0)+p.max(0))*.5
    axes = _principal(t-offset,a) if options.symmetry else _intrinsic(p)
    if np.array_equal(axes,np.eye(3)) and not np.any(offset):
        return t,None
    loc = (p-offset)@axes
    center = (loc.max(0)+loc.min(0))*.5
    origin = offset+axes@center
    loc -= center
    grid = 0.
    if options.weld_m is None:
        # Two decimal orders below the default weld. Keep exact input
        # precision whenever a weld tolerance was explicitly requested.
        decimals = int(12-np.floor(np.log10(np.ptp(loc,axis=0).max())))
        loc = np.round(loc,decimals)
        grid = 10.**(-decimals)
    return loc.reshape(t.shape),LocalFrame(origin,axes,grid)
