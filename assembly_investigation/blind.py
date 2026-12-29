"""Guide-only independent calculations, before inspecting GRIM.
All lengths in m, frequencies in Hz, angles in degrees, fields in coherent
amplitude units. Inputs for one frequency and look at a time. Jones matrices
in (V,H) order with same basis at transmission and reception. Choose V up
and H increasing azimuth. These basis signs and the two-way phase sign are
assumptions, not specified by the workflow. No mesh reader, shadow rays,
validation, phase-center file conversion or curved surface fitting. Use
explicit normals and locations in mesh axes relative to the chosen origin.
"""
import numpy as np

def unit(x):
    return np.asarray(x) / np.linalg.norm(x)

def view(az, el):
    a, e = np.deg2rad((az, el))
    u = np.array([np.cos(a)*np.cos(e), np.sin(a)*np.cos(e), np.sin(e)])
    h = np.array([-np.sin(a), np.cos(a), 0.])
    return u, np.stack((np.cross(u,h), h))

def grid(az, el, table):
    """Full periodic azimuth, bounded elevation, one frequency.
    table shape (len(el),len(az),2,2)."""
    a, e = np.asarray(az), np.asarray(el)
    def read(x, y):
        if not e[0]-1e-8 <= y <= e[-1]+1e-8:
            raise ValueError('elevation outside table')
        j = np.clip(e.searchsorted(y), 0, len(e)-1)
        i = max(0,j-1)
        def ring(k):
            xx = (x-a[0])%360+a[0]
            hi = a.searchsorted(xx, side='right')
            lo = hi-1
            upper = a[hi] if hi<len(a) else a[0]+360
            w = (xx-a[lo]) / (upper-a[lo])
            return (1-w)*table[k,lo] + w*table[k,hi%len(a)]
        if j==i:
            return ring(i)
        w = (y-e[i]) / (e[j]-e[i])
        return (1-w)*ring(i) + w*ring(j)
    return read

def copies(rows, mirror=None, sheet=False):
    """Each row is (xyz, normal, roll_vector). Exact or nearly identical
    point images suppressed except on two-sided sheets. Give explicit roll
    in the tangent plane. No 'angle' inference on tilted panels."""
    rows = [tuple(np.asarray(x,float) for x in row) for row in rows]
    if not rows:
        return
    tol = max(np.max(abs(p)) for p,n,r in rows)*1e-4
    M = np.eye(3)
    for p,n,r in rows:
        yield p,n,r,M
    if mirror:
        M = np.eye(3)
        j = 'xyz'.index(mirror)
        M[j,j] = -1
        for p,n,r in rows:
            if not any(np.linalg.norm(q-M@p)<=tol and
                       (not sheet or m@(M@n)>0) for q,m,_ in rows):
                yield p,n,r,M

class Sum:
    def __init__(self, f, az, el, body, turned=0., sign=1):
        self.u, self.basis = view(az-turned,el)
        self.s = np.array(body, complex, copy=True)
        self.k2 = sign*4*np.pi*f/299792458.
        self.f = f

    def fixed(self, with_part, without=0.):
        """Preselected samples, same look and axes. Includes ring deltas."""
        self.s += np.asarray(with_part) - without

    def points(self, rows, read, mirror=None, sheet=False, both=False):
        """Use a reflected frame for the mirror, including the basis.
        read(local_az,local_el) returns the 2x2 interpolated response."""
        for p,n,r,M in copies(rows,mirror,sheet):
            z = unit(n)
            y = unit(np.cross(z,r))
            Q = M @ np.column_stack((np.cross(y,z),y,z))
            x0,y0,z0 = self.u @ Q
            a,e = np.rad2deg([np.arctan2(y0,x0), np.arctan2(z0,np.hypot(x0,y0))])
            if not both and e < -.25-1e-10:
                continue
            # Clamp table lookup only. The physical basis is still transverse.
            R = view(a,e)[1] @ Q.T @ self.basis.T
            J = read(a, e if both else max(0.,e))
            self.s += np.exp(1j*self.k2*(self.u @ (M@p))) * (R.T@J@R)

    def line(self, start, end, normal, read, slant=False):
        """Straight segment, constant normal. Input read(f, cut) must return
        ALREADY converted (TM,TE) amplitudes per meter, E parallel to the
        projected line for TM. The conversion factor is absent in the guide.
        Assumes a rectangular aperture with constant illumination."""
        start,end = np.asarray(start),np.asarray(end)
        t,n = unit(end-start),unit(normal)
        L = np.linalg.norm(end-start)
        a = t@self.u
        c = np.linalg.norm(np.cross(t,self.u))
        if c < 1e-12 or n@self.u < -np.sin(np.deg2rad(.25))-1e-12:
            return
        cut = np.rad2deg(np.arctan2(max(0.,n@self.u),np.cross(t,n)@self.u))
        J = np.diag(read(self.f*c if slant else self.f,cut))
        R = np.stack((unit(t-a*self.u), np.cross(t,self.u)/c)) @ self.basis.T
        center = self.u @ ((start+end)*.5)
        window = L*np.sinc(self.k2*a*L/(2*np.pi))
        self.s += window*np.exp(1j*self.k2*center) * (R.T@J@R)

def standing(read):
    """For axial symmetry, transverse H of a horizontal +x-axis body at
    elevation zero is meridional, V is circumferential. Assume no cross-pol."""
    return lambda az,el: np.diag(np.diag(read(90.-el,0.))[::-1])
