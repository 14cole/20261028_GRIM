"""Native direct-flux kernel (libghost_far) and the SciPy fallback against a multiprecision evaluation that uses the
SAME quadrature nodes, so the difference is kernel evaluation error only (table interpolation, recurrences, contraction).
usage: fx_native.py ROOT OUT.json
"""
import json, sys, os
import numpy as np, mpmath as mp
root, out = sys.argv[1:3]; sys.path.insert(0, root)
os.environ['GHOST_2D_DIRECT_FLUX'] = '1'
from ghost_backend.twod.assembly import direct_flux as flux
from ghost_backend.twod.assembly.geometry_plan import AssemblyGeometry
from ghost_backend.twod.assembly.kernels import KernelTable
from ghost_backend.twod.assembly.native import far
from ghost_backend.twod.geometry import LinearNode, LinearElement, LinearMesh
mp.mp.dps = 30
def mesh(count, gap, scale2):
    nodes, elements = [], []; base = 0
    for j in range(2):
        t = np.arange(count)/count; s = t + .1*np.sin(2*np.pi*t + .7*j)/(2*np.pi); th = -2*np.pi*s
        r = .1*(1 + .2*np.cos(3*th + .4) + .1*np.sin(5*th))*(scale2 if j else 1.)
        xy = np.column_stack((r*np.cos(th) + j*gap, .8*r*np.sin(th) + .03*j))
        nodes.extend(LinearNode(p, (j, i)) for i, p in enumerate(xy))
        for i, a in enumerate(xy):
            b = xy[(i+1) % count]; L = np.linalg.norm(b-a); tg = (b-a)/L
            elements.append(LinearElement('l%d' % j, 3, 0, j+1, 0, (base+i, base+(i+1) % count), a, b, (a+b)/2, tg, np.array([-tg[1], tg[0]]), L, len(elements)))
        base += count
    return LinearMesh(nodes, elements)
rep = dict(rows=[], flux_library=far.flux_library() is not None)
rng = np.random.default_rng(5)
for k in (1.5, 0.2, 6.0, 2.-.3j, 1.3-.9j, 3.-1.5j, .5-.45j):
    for gap, scale2 in ((.45, 1.), (3., .5), (12., 2.)):
        m = mesh(60, gap, scale2); g = AssemblyGeometry(m)
        try: table = KernelTable(k, g.domain_upper)
        except Exception as exc:
            rep['rows'].append(dict(k=[complex(k).real, complex(k).imag], gap=gap, table_rejected=str(exc)[:120])); print(rep['rows'][-1]); table = None
        for order in (2, 3, 4, 6, 9):
            x, w = np.polynomial.legendre.leggauss(order); x, w = (x+1)/2, w/2; phi = np.column_stack((1-x, x))
            pts = g.p0[:, None] + x[None, :, None]*g.segments[:, None]
            a = rng.choice(60, 5, replace=False); b = 60 + rng.choice(60, 6, replace=False); mask = np.ones((5, 6), bool); mask[1, 2] = False
            args = (k, pts[a], pts[b], w, phi, g.normals[a], g.normals[b], mask)
            numpy_w = flux.smooth_numpy(*args)
            native = far.far_block(table, *args, True, True, False, False, direct_flux=True) if table is not None and table.native_checked and far.flux_library() is not None else None
            plain = far.far_block(table, *args, True, True, False, False) if native is not None else None
            K = mp.mpc(complex(k).real, complex(k).imag); ref = np.zeros((4, 5, 6), complex)
            for i in range(5):
                for j in range(6):
                    if not mask[i, j]: continue
                    no, ns = g.normals[a[i]], g.normals[b[j]]; nn = mp.mpf(float(no[0]))*mp.mpf(float(ns[0])) + mp.mpf(float(no[1]))*mp.mpf(float(ns[1]))
                    acc = [mp.mpc(0)]*4
                    for qa in range(order):
                        for qb in range(order):
                            dx = mp.mpf(float(pts[a[i], qa, 0])) - mp.mpf(float(pts[b[j], qb, 0])); dy = mp.mpf(float(pts[a[i], qa, 1])) - mp.mpf(float(pts[b[j], qb, 1])); r = mp.sqrt(dx*dx + dy*dy)
                            A = (dx*float(no[0]) + dy*float(no[1]))/r; B = (dx*float(ns[0]) + dy*float(ns[1]))/r
                            G = mp.mpc(0, .25)*mp.hankel2(0, K*r); Gp = -mp.mpc(0, .25)*K*mp.hankel2(1, K*r)
                            val = -K*K*G*A*B + Gp/r*(nn - 2*A*B); ww = mp.mpf(float(w[qa]))*mp.mpf(float(w[qb]))
                            for s in range(4): acc[s] = acc[s] + ww*float(phi[qa, s//2])*float(phi[qb, s % 2])*val
                    ref[:, i, j] = [complex(v) for v in acc]
            sel = np.broadcast_to(mask, ref.shape); scale = np.abs(ref[sel])
            row = dict(k=[complex(k).real, complex(k).imag], gap=gap, order=order, native_available=native is not None,
                       kr=[float(abs(k)*max(gap - .3, .05)), float(abs(k)*(gap + .3))], atten=float(-complex(k).imag*gap),
                       scipy_err=float(np.max(np.abs(numpy_w - ref)[sel]/scale)), scipy_masked_zero=bool(np.all(numpy_w[:, 1, 2] == 0)))
            if native is not None:
                row.update(native_err=float(np.max(np.abs(native[3] - ref)[sel]/scale)), native_masked_zero=bool(np.all(native[3][:, 1, 2] == 0)),
                           other_outputs_identical=bool(all(np.array_equal(u, v) for u, v in zip(native[:3], plain) if u is not None)))
            rep['rows'].append(row)
            print(row)
open(out, 'w').write(json.dumps(rep))
