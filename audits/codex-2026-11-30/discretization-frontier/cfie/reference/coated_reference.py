"""Complex 2-D monostatic field of a circular concentric PEC-core dielectric annulus."""
import numpy as np
from scipy import special

C0 = 299792458.


def medium_index(eps, mu):
    """Limiting-absorption choice for exp(+i omega t) and outgoing Hankel second kind."""
    index = np.sqrt(complex(eps)*complex(mu))
    if index == 0:
        raise ValueError("The reference requires finite nonzero shell parameters.")
    tol = 64*np.finfo(float).eps*max(1.,abs(index))
    if index.imag > tol or (abs(index.imag) <= tol and (complex(mu)/index).real < 0):
        index = -index
    return index


def modes(frequency_hz, core_radius, outer_radius, eps, mu, polarization, extra=0):
    """Column-equilibrated three-unknown modal system, without dividing by core Bessel values."""
    if not (np.isfinite(frequency_hz) and frequency_hz > 0 and
            np.isfinite(core_radius) and np.isfinite(outer_radius) and 0 < core_radius <= outer_radius):
        raise ValueError("Supply positive frequency and ordered, positive finite radii in meters.")
    if polarization not in ("TE","TM") or not np.isfinite(eps) or not np.isfinite(mu):
        raise ValueError("Supply TE or TM and two finite shell parameters.")
    k0 = 2*np.pi*frequency_hz/C0
    az = k0*outer_radius
    index = medium_index(eps,mu)
    bz = az*index
    order = int(np.ceil(max(az,abs(bz)) + 4.3*np.cbrt(max(az,abs(bz))) + 18)) + extra
    n = np.arange(order+1)
    air = special.jv(n,az)
    dair = special.jvp(n,az)
    wave = special.hankel2(n,az)
    dwave = special.h2vp(n,az)
    if core_radius == outer_radius:
        return -(dair/dwave if polarization=="TE" else air/wave)
    interior_z = k0*index*core_radius
    eta = index/(eps if polarization=="TE" else mu)
    core_j = (special.jvp if polarization=="TE" else special.jv)(n,interior_z)
    core_y = (special.yvp if polarization=="TE" else special.yv)(n,interior_z)
    A = np.zeros((len(n),3,3),complex)
    A[:,0,:] = np.column_stack((wave,-special.jv(n,bz),-special.yv(n,bz)))
    A[:,1,:] = np.column_stack((dwave,-eta*special.jvp(n,bz),-eta*special.yvp(n,bz)))
    A[:,2,1] = core_j
    A[:,2,2] = core_y
    rhs = np.column_stack((-air,-dair,np.zeros_like(air)))
    columns = np.max(abs(A),axis=1)
    if np.any(columns==0) or not np.all(np.isfinite(columns)):
        raise ValueError("Modal special functions exceeded the representable range at these parameters.")
    A /= columns[:,None,:]
    rows = np.max(abs(A),axis=2)
    solution = np.linalg.solve(A/rows[:,:,None],(rhs/rows)[:,:,None])[:,:,0]/columns
    return solution[:,0]


def bare_fields(frequency_hz, core_radius, outer_radius, eps, mu, angles_deg, center_m):
    """Return TE/VV and TM/HH bare complex amplitudes. Angles are GHOST observation directions."""
    angles = np.asarray(angles_deg,dtype=float)
    center = np.asarray(center_m,dtype=float)
    if angles.ndim != 1 or center.shape != (2,) or not np.all(np.isfinite(center)) or not np.all(np.isfinite(angles)):
        raise ValueError("Supply a finite one-dimensional angle array and a finite 2-D center.")
    phi = np.deg2rad(angles)
    k0 = 2*np.pi*frequency_hz/C0
    phase = np.exp(2j*k0*(center[0]*np.cos(phi) + center[1]*np.sin(phi)))
    output = {}
    for pol in ("TE","TM"):
        c = modes(frequency_hz,core_radius,outer_radius,eps,mu,pol)
        # n and -n have identical scattering coefficients. exp(i n*pi) = (-1)^n.
        alternating = (-1.)**np.arange(1,len(c))
        output[pol] = -4j*(c[0]+2*np.sum(c[1:]*alternating))*phase
    return output
