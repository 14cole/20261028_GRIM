"""two_fins.py CHECKOUT GHZ ELEVATION [BEVEL_DEG]: the double reflection between two beveled fins at a right angle, GRIM against an exact reference.
Reference (written here, nothing from GRIM): each flat face reflects a plane wave; the lit polygon on every face of the other fin is found by projection and clipping, and the
physical-optics integral over that polygon is evaluated in closed form. Each fin: 300 mm chord, 300 mm span, 6 mm thick, flat bevels at front and rear."""
import sys; sys.dont_write_bytecode = True
tree, ghz, el = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); bevel = float(sys.argv[4]) if len(sys.argv) > 4 else 6.843; sys.path[:0] = [tree, tree+'/tools/GHOST']
import numpy as np
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
C, T, W = .3, .003, 0; w = T/np.tan(np.radians(bevel)); section = [(0., 0.), (w, T), (C-w, T), (C, 0.), (C-w, -T), (w, -T)]  # (z, thickness)
def fin(turned):
    at = (lambda s, t, z: (s, t, z)) if not turned else (lambda s, t, z: (t, s, z))
    faces = []
    for (z0, t0), (z1, t1) in zip(section, section[1:]+section[:1]): faces.append(np.array([at(.1, t0, z0), at(.1, t1, z1), at(.4, t1, z1), at(.4, t0, z0)]))
    for s in (.1, .4): faces.append(np.array([at(s, t, z) for z, t in section]))
    middle = np.array(at(.25, 0., .15)); out = []
    for f in faces:
        n = np.cross(f[1]-f[0], f[2]-f[0]); out.append(f if n@(f.mean(axis=0)-middle) > 0 else f[::-1])
    return out
fins = [fin(False), fin(True)]; tri = np.array([f[[0, i, i+1]] for one in fins for f in one for i in range(1, len(f)-1)])
def unit(v): return v/np.linalg.norm(v)
def polygon_integral(p, q):
    """integral of exp(-j q.r) over the flat polygon p"""
    n = sum(np.cross(p[i]-p[0], p[i+1]-p[0]) for i in range(1, len(p)-1))
    if np.linalg.norm(n) < 1e-14: return 0j
    n = unit(n); across = q-(q@n)*n; size = across@across; total = 0j
    if size < 1e-12:
        a = .5*np.linalg.norm(sum(np.cross(p[i]-p[0], p[i+1]-p[0]) for i in range(1, len(p)-1))); return a*np.exp(-1j*q@p[0])
    for a, b in zip(p, np.roll(p, -1, axis=0)):
        e = b-a; total += (np.cross(e, n)@across)*np.exp(-.5j*q@(a+b))*np.sinc(q@e/2/np.pi)
    return total*1j/size
def clipped(p, window, n):
    for a, b in zip(window, np.roll(window, -1, axis=0)):
        inside = np.cross(n, b-a); d = (p-a)@inside; out = []
        for i in range(len(p)):
            j = (i+1) % len(p)
            if d[i] >= 0: out.append(p[i])
            if (d[i] >= 0) != (d[j] >= 0): out.append(p[i]+(p[j]-p[i])*d[i]/(d[i]-d[j]))
        p = np.array(out)
        if len(p) < 3: return None
    return p
k = 2*np.pi*ghz*1e9/299792458.; lam = 2*np.pi/k
def reference(L):
    d = -L; eh = unit(np.cross([0, 0, 1.], L)); ev = np.cross(L, eh); out = np.zeros(2, complex)
    for first, second in ((0, 1), (1, 0)):
        for f in fins[first]:
            nf = unit(np.cross(f[1]-f[0], f[2]-f[0]))
            if d@nf >= -1e-9: continue
            r = d-2*(d@nf)*nf
            for g in fins[second]:
                ng = unit(np.cross(g[1]-g[0], g[2]-g[0]))
                if r@ng >= -1e-9 or L@ng <= 0: continue
                way = ((g[0]-f)@ng)/(r@ng)
                if way.max() <= 0: continue
                hit = f+way[:, None]*r; n = unit(sum(np.cross(hit[i]-hit[0], hit[i+1]-hit[0]) for i in range(1, len(hit)-1)))
                p = clipped(hit if n@ng > 0 else hit[::-1], g, ng)
                if p is None: continue
                area = polygon_integral(p, k*(r+d))*np.exp(-2j*k*(d@nf)*(nf@f[0]))
                for i, e in enumerate((ev, eh)): out[i] += e@np.cross(ng, np.cross(r, 2*(nf@e)*nf-e))*area/lam
    return out
az = np.arange(5., 85.1, 1.); a, b = np.radians(az), np.radians(el); looks = np.stack([np.cos(b)*np.cos(a), np.cos(b)*np.sin(a), np.full(len(a), np.sin(b))], 1)
exact = np.array([reference(L) for L in looks]); shape = MeshShape(tri)
got = [MeshBody(shape, bounces=n).fields(looks, [ghz], workers=1)[:, 0, :2] for n in (2, 1)]; ours = got[0]-got[1]
db = lambda v: 20*np.log10(np.maximum(abs(v), 1e-12))+10*np.log10(4*np.pi); x, y = db(exact), db(ours); near = x > x.max()-40; off = abs(y-x)
print(f'{tree[-4:]} {ghz:g} GHz, elevation {el:g}, bevel {bevel:.1f} deg: peak {x.max():.1f} dBsm; ' + '; '.join(f"{p}: median {np.median(off[near[:, i], i]):.2f} dB, more than 3 dB off {100*(off[near[:, i], i] > 3).mean():.0f}% of {near[:, i].sum()} looks within 40 dB of the peak, at most {off[near[:, i], i].max():.1f}" for i, p in enumerate(('VV', 'HH'))))
