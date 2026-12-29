"""Independent 3-D resistive sheet Galerkin solver. See design.md."""
import numpy as np
from scipy.linalg import solve
from numpy.polynomial.legendre import leggauss
from itertools import product
from functools import lru_cache

INCH, C, ETA = .0254, 299792458., 376.730313668


def autocorr(x):
    a = abs(x)
    return np.maximum(1-a, 0.), np.where(
        a <= 1, (4-6*a*a+3*a**3)/6, np.maximum(2-a, 0.)**3/6)


@lru_cache(maxsize=4)
def integrals(ny, nz, h, k, order):
    """Pulse-pulse, y and z rooftop mutual integrals of the scalar Green function."""
    # Accumulate unit-square offsets of 3 autocorrelations against G on each cell.
    # Fold to the first quadrant. For the square beside the origin, use a Duffy split.
    u, w = leggauss(order)
    u = (u+1)/2
    scale = h**3/(4*np.pi)
    out = np.zeros((3, ny+2, nz+2), complex)
    i, j = np.ogrid[:ny+4, :nz+4]
    for a, b in product(range(order), repeat=2):
        wt = scale*w[a]*w[b]/4
        x, y = u[a], u[b]
        r = np.hypot(i+x, j+y)
        g = np.exp(-1j*k*h*r)/r
        # Singular cell integrated separately below with varying spline weights.
        g[0, 0] = 0
        for sx, sy in product((-1, 1), repeat=2):
            for t, v in product(range(-2, 3), repeat=2):
                px, rx = autocorr(t+sx*x)
                py, ry = autocorr(v+sy*y)
                weight = np.array([px*py, rx*py, px*ry])
                # folded coordinate i maps to displacement m = sx*i - t (nonnegative)
                def index(n, s, off):
                    m = np.arange(max(0, -off) if s == 1 else 0,
                                  n+2 if s == 1 else max(0, 1-off))
                    return m, (m+off)*s
                if weight.any():
                    m, im = index(ny, sx, t)
                    l, il = index(nz, sy, v)
                    out[:, m[:, None], l] += wt*weight[:, None, None]*g[im[:, None], il]
                if t <= 0 and v <= 0:
                    for p, q in ((x, x*y), (x*y, x)):
                        radius = np.hypot(p, q)
                        px, rx = autocorr(t+sx*p)
                        py, ry = autocorr(v+sy*q)
                        out[:, -t, -v] += (wt*x*np.exp(-1j*k*h*radius)/radius
                                           *np.array([px*py, rx*py, px*ry]))
    return out


def tables(ny, nz, h, k, rs, order):
    """Matrix between rooftops as a function of integer half-cell displacement."""
    pulse, yy, zz = integrals(ny, nz, h, k, order)
    p, q = np.ogrid[-ny:ny+1, -nz:nz+1]
    def g(i, j):
        return pulse[abs(i), abs(j)]
    for ax, (i, j, a) in enumerate(((p, q, yy), (q, p, zz))):
        derivative = 2*g(p, q)
        for s in (-1, 1):
            derivative -= g(p+s, q) if ax == 0 else g(p, q+s)
        m = h*h*np.where(j == 0, autocorr(i)[1], 0)
        # same-axis tables stored separately below
        val = rs/ETA*m+1j*k*(a[abs(p), abs(q)]-derivative/(h*k)**2)
        if ax == 0:
            ymat, ymass = val, m
        else:
            zmat, zmass = val, m
    p, q = p[:-1], q[:, :-1]
    cross = g(p, q+1) - g(p, q) - g(p+1, q+1) + g(p+1, q)
    yz = -1j*cross/(k*h*h)
    return [(ymat, ymass), (zmat, zmass), (yz, None)]


def rooftops(length, width, pitch, gap):
    """Positive-quadrant rooftops in half-cell integers. All dimensions in inches."""
    ny, nz = round(length/pitch), round(width/pitch)
    assert ny % 2 == nz % 2 == 0
    y, z = np.mgrid[1-ny:ny:2, 1-nz:nz:2]
    metal = ~((abs(y)*pitch < 24) & (abs(z)*pitch < gap))
    ys, zs, comps = [], [], []
    for ax in (0, 1):
        i = np.flatnonzero((metal & np.roll(metal, -1, axis=ax))
                           & (y+(ax == 0) >= 0) & (z+(ax == 1) >= 0)
                           & ((y < ny-1) if ax == 0 else (z < nz-1)))
        ys.extend(y.flat[i]+(ax == 0))
        zs.extend(z.flat[i]+(ax == 1))
        comps.extend([ax]*len(i))
    return ny, nz, np.array(ys), np.array(zs), np.array(comps)


def parity_matrix(tab, ny, nz, y, z, comp, ry, rz, norm):
    """Q.T @ Z @ Q, Q an orthonormal signed reflection basis."""
    n = len(y)
    out = np.zeros((n, n), complex)
    loss = np.zeros((n, n))
    for a in (0, 1):
        for b in range(a, 2):
            row, col = np.where(comp == a)[0], np.where(comp == b)[0]
            kernel, mass = tab[a if a == b else 2]
            s, t = np.ix_(row, col)
            for sy, sz in product((1, -1), repeat=2):
                w = norm[s]/norm[t]
                if sy < 0:
                    w *= ry[t]*(y[t] != 0)
                if sz < 0:
                    w *= rz[t]*(z[t] != 0)
                iy, iz = ny+(y[s]-sy*y[t])//2, nz+(z[s]-sz*z[t])//2
                out[s, t] += kernel[iy, iz]*w
                if mass is not None:
                    loss[s, t] += mass[iy, iz]*w
            if a != b:
                out[t, s] = out[s, t]
    assert np.max(abs(out-out.T)) < 1e-13
    return out, loss


def power_check(y, z, comp, amps, h, k, samples=28):
    """Integrated scattering cross section from direct two-axis angular quadrature."""
    u, wt = leggauss(samples)
    phi = np.arange(samples*2)*np.pi/samples
    sy, sz = (np.sqrt(1-u[:, None]**2)*np.cos(phi),
              np.sqrt(1-u[:, None]**2)*np.sin(phi))
    total = 0.
    for a, b, w in zip(sy, sz, wt):
        trans = []
        for axis in (0, 1):
            i = np.where(comp == axis)[0]
            p = np.exp(1j*k*h/2*(a[:, None]*y[i]+b[:, None]*z[i]))
            ft = (h*h*np.sinc(k*h*a/(2*np.pi))**(1+(axis == 0))
                  *np.sinc(k*h*b/(2*np.pi))**(1+(axis == 1)))
            trans.append(ft*(p@amps[i]))
        v, t = trans
        total += w*np.mean(abs(v)**2+abs(t)**2-abs(a*v+b*t)**2)
    return k*k/(8*np.pi)*total


def solve_panel(f, az, gap=1, length=24, width=6, pitch=.25, rs=50., order=6, check=False, partition=False):
    """Return F_HH, F_VV in meters. f GHz, azimuth in degrees."""
    ny, nz, y, z, comp = rooftops(length, width, pitch, gap)
    h, k = pitch*INCH, 2*np.pi*f*1e9/C
    a = np.deg2rad(np.array(az))
    tab = tables(ny, nz, h, k, rs, order)
    result = np.zeros((2, len(a)), complex)
    parts_field = np.zeros((3, 2, len(a)), complex)
    for pol, even_y in product((0, 1), (1, -1)):
        # Excited component even in z. The other component reverses on reflection.
        same = np.where(comp == pol, 1, -1)
        mask = ((y != 0) | (same*even_y == 1)) & ((z != 0) | (same == 1))
        i, j, axis = y[mask], z[mask], comp[mask]
        ry, rz = even_y*same[mask], same[mask]
        norm = np.sqrt((1+(i != 0).astype(int))*(1+(j != 0).astype(int)))
        mat, loss = parity_matrix(tab, ny, nz, i, j, axis, ry, rz, norm)
        phase = np.exp(.5j*h*k*np.sin(a)*i[:, None])
        ft = h*h*np.sinc(h*k*np.sin(a)/(2*np.pi))**(2-pol)
        load = ((phase+even_y*phase.conj())*.5*(norm*(axis == pol))[:, None]
                *ft*(np.cos(a) if pol == 0 else -1.))
        sol = solve(mat, load, assume_a="sym", overwrite_a=True)
        field = -1j*k/(4*np.pi)*np.sum(load*sol, axis=0)
        if partition:
            # Integrate the actual solved current on |y| <= 9, |y| <= 12 and |z| <= 2.
            # All three boundaries follow grid lines. Only rooftops directed along
            # the cut coordinate and centered on the boundary are split.
            for region, (position, limit) in enumerate([(i, 9), (i, 12), (j, 2)]):
                edge = round(2*limit/pitch)
                assert edge % 2 == 0 and np.isclose(edge*pitch, 2*limit)
                restricted = load.copy()
                restricted[position > edge] = 0
                if region == 2:
                    restricted[j == edge] *= .5
                elif pol == 0:
                    # Integral of the negative half tent on the positive boundary.
                    b = -1j*h*k*np.sin(a)
                    nz_b = b != 0
                    half = np.full_like(b, .5)
                    half[nz_b] = (np.expm1(b[nz_b])-b[nz_b])/b[nz_b]**2
                    edge_wave = phase[i == edge]*half
                    restricted[i == edge] = ((edge_wave+even_y*edge_wave.conj())*.5
                                              *norm[i == edge, None]*h*h*np.cos(a))
                parts_field[region, pol] += -1j*k/(4*np.pi)*np.sum(restricted*sol, axis=0)
        if check and even_y == 1:
            idx = np.where(a == 0)[0][0]
            amp = sol[:, idx]
            absorbed = rs/ETA*np.vdot(amp, loss@amp).real
            extinct = -4*np.pi/k*field[idx].imag
            parts = []
            for s, t in product((1, -1), repeat=2):
                ok = ((i != 0) | (s == 1)) & ((j != 0) | (t == 1))
                sign = (ry if s < 0 else 1)*(rz if t < 0 else 1)
                parts.append((s*i[ok], t*j[ok], axis[ok], (sign*amp/norm)[ok]))
            scatter = power_check(*(np.concatenate(p) for p in zip(*parts)), h, k)
            residual = (absorbed+scatter)/extinct-1
            print(f"optical theorem {f=} {gap=} {pol=} {residual=:.3g}")
            assert abs(residual) < 1e-7
        result[pol] += field
    return np.concatenate((result[None], parts_field)) if partition else result
