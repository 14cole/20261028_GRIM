"""Independent entry-level check of the hypersingular operator W of PR #61.

usage: fx_entries.py ROOT OUT.json CASE [key=value ...]
For one mesh and wavenumber, assemble W three ways with the product code
  weak    GHOST_2D_DIRECT_FLUX=0   (weak Maue form, the existing method)
  direct  GHOST_2D_DIRECT_FLUX=1   (native kernel)
  scipy   GHOST_2D_DIRECT_FLUX=1 with the native flux entry point hidden (SciPy fallback)
and compare selected entries with my own references, which share no code with the product:
  mp_direct  40-digit Gauss-Legendre integration of  phi_i phi_j n_x^T Hess(G) n_y  over the four panel pairs
  mp_weak    40-digit integration of  G phi_i' phi_j' - k^2 (n_x.n_y) G phi_i phi_j  (weak Maue form)
The agreement of mp_direct and mp_weak is the numerical proof of the identity including the endpoint terms.
G = (i/4) H0^(2)(k r) up to the overall sign used by the product (determined from the weak matrix).
keys: n=40 (panels per loop) k=2 gap=.41 pairs=60 seed=1 digits=40 order=16 block=1 (also mp reference of a whole block)
CASE selects the geometry builder below.
"""
import json, os, sys, time
import numpy as np
root, out, case = sys.argv[1:4]
kw = dict(a.split('=', 1) for a in sys.argv[4:])
sys.path.insert(0, root)
import mpmath as mp
from unittest.mock import patch
from ghost_backend.execution.options import execution_scope
from ghost_backend.twod import operators
from ghost_backend.twod.assembly import direct_flux as flux
from ghost_backend.twod.assembly.native import far
from ghost_backend.twod.geometry import LinearNode, LinearElement, LinearMesh

n = int(kw.get('n', 40)); k = complex(kw.get('k', '2')); k = k.real if k.imag == 0 else k
gap = float(kw.get('gap', .41)); rng = np.random.default_rng(int(kw.get('seed', 1)))
mp.mp.dps = int(kw.get('digits', 40)); order = int(kw.get('order', 16))

def loop_points(kind, count, j):
    """Clockwise or counter-clockwise closed polygons; all are asymmetric."""
    t = np.arange(count)/count
    if kind == 'ellipse':
        th = -2*np.pi*t; return np.column_stack((.1*np.cos(th), .09*np.sin(th)))
    if kind == 'distorted':   # no symmetry, nonuniform panel lengths (graded toward one side)
        s = t + .12*np.sin(2*np.pi*t + .4*j)/(2*np.pi); th = -2*np.pi*s
        r = .1*(1 + .22*np.cos(3*th + .5) + .11*np.sin(5*th - .3*j))
        x, y = r*np.cos(th), .8*r*np.sin(th); return np.column_stack((x + .35*x*y*10 + .1*y, y + .05*x))
    if kind == 'quad':        # flat-sided, unequal quadrilateral with equal panel counts per side
        c = np.array([[-.09, -.05], [.11, -.07], [.08, .06], [-.06, .09]])[::-1]*(1 + .15*j)
        per = count//4; pts = []
        for a in range(4):
            p, q = c[a], c[(a+1) % 4]
            for i in range(per): pts.append(p + (q-p)*i/per)
        return np.array(pts)
    if kind == 'ccw':
        th = 2*np.pi*t; return np.column_stack((.1*np.cos(th), .07*np.sin(th) + .02*np.cos(2*th)))
    raise SystemExit('kind')

def build(spec):
    nodes, elements = [], []; base = 0
    for j, (kind, count, shift, scale, mats) in enumerate(spec):
        xy = loop_points(kind, count, j)*scale + np.asarray(shift)
        nodes.extend(LinearNode(p, (j, i)) for i, p in enumerate(xy))
        for i, a in enumerate(xy):
            b = xy[(i+1) % count]; length = np.linalg.norm(b-a); t = (b-a)/length
            elements.append(LinearElement('loop%d' % j, 3, 0, mats[0], mats[1], (base+i, base+(i+1) % count), a, b, (a+b)/2, t,
                                          np.array([-t[1], t[0]]), length, len(elements)))   # product convention: normal = J tangent
        base += count
    return LinearMesh(nodes, elements)

CASES = {
    'ellipses': [('ellipse', n, (0, 0), 1., (1, 0)), ('ellipse', n, (gap, .012), 1., (2, 0))],
    'distorted': [('distorted', n, (0, 0), 1., (1, 0)), ('distorted', n + 8, (gap, .03), .8, (2, 0))],
    'quads': [('quad', n, (0, 0), 1., (1, 0)), ('quad', n, (gap, -.02), 1., (2, 0))],
    'mixed_orient': [('distorted', n, (0, 0), 1., (1, 0)), ('ccw', n, (gap, .02), 1., (0, 2))],
    'nested': [('ellipse', 4*n, (0, 0), 4., (1, 0)), ('distorted', n, (.05, .02), .6, (2, 1))],
    'three': [('distorted', n, (0, 0), 1., (1, 0)), ('quad', n, (gap, .05), 1., (2, 0)), ('ccw', n, (-.2, gap), 1.3, (0, 3))],
}
mesh = build(CASES[case]); N = len(mesh.nodes)
f = operators._assemble_linear_hypersingular_matrix
rep = dict(case=case, k=[complex(k).real, complex(k).imag], n=n, nodes=N, gap=gap, digits=mp.mp.dps)
lengths = np.array([e.length for e in mesh.elements]); h = lengths.max(); rep['h'] = float(h); rep['kh'] = float(abs(k)*h); rep['h_ratio'] = float(h/lengths.min())
t0 = time.perf_counter()
with execution_scope(dict(assembly_threads=1, blas_threads=1)):
    with patch.dict(os.environ, GHOST_2D_DIRECT_FLUX='0'): weak = f(mesh, k)
    with patch.dict(os.environ, GHOST_2D_DIRECT_FLUX='1'):
        with patch.object(flux, 'selection', wraps=flux.selection) as sel:
            direct = f(mesh, k)
        rep['selection_called'] = sel.call_count; rep['native_flux_available'] = far.flux_library() is not None
        with patch.object(far, 'flux_library', return_value=None), patch.object(flux, 'smooth_numpy', wraps=flux.smooth_numpy) as fb:
            scipy_w = f(mesh, k)
        rep['scipy_fallback_called'] = fb.call_count
        with patch.object(operators, '_NATIVE_FAR', False): numpy_far = f(mesh, k)
rep['assemble_seconds'] = time.perf_counter() - t0
weak, direct, scipy_w, numpy_far = (np.asarray(a) for a in (weak, direct, scipy_w, numpy_far))
changed = direct != weak; rep['entries'] = int(N*N); rep['entries_changed_by_direct'] = int(changed.sum())
xy = np.array([nd.xy for nd in mesh.nodes]); dist = np.linalg.norm(xy[:, None] - xy[None], axis=2)
reach = max(24., 3. + 2.)*h; rep['reach'] = float(reach)
eligible = dist >= reach
rep['changed_but_below_reach'] = int((changed & ~eligible).sum()); rep['unchanged_above_reach'] = int((~changed & eligible).sum()); rep['eligible_pairs'] = int(eligible.sum())
rep['direct_symmetry'] = float(np.max(np.abs(direct - direct.T))/np.max(np.abs(direct))); rep['weak_symmetry'] = float(np.max(np.abs(weak - weak.T))/np.max(np.abs(weak)))
rep['native_vs_scipy_max_rel'] = float(np.max(np.abs(direct - scipy_w)[eligible]/np.abs(scipy_w)[eligible])) if eligible.any() else None
rep['native_vs_scipy_identical_below_reach'] = bool(np.array_equal(direct[~eligible], scipy_w[~eligible]))
rep['numpy_far_vs_native_max_rel'] = float(np.max(np.abs(direct - numpy_far)[eligible]/np.abs(direct)[eligible])) if eligible.any() else None

# ---- independent multiprecision references -------------------------------------------------
def gauss(m):
    xs, ws = np.polynomial.legendre.leggauss(m)   # double nodes refined in multiprecision by Newton
    nodes = []
    for x0 in xs:
        x = mp.mpf(float(x0))
        for _ in range(6):
            p0, p1 = mp.mpf(1), x
            for l in range(2, m+1): p0, p1 = p1, ((2*l-1)*x*p1 - (l-1)*p0)/l
            dp = m*(x*p1 - p0)/(x*x - 1); x -= p1/dp
        p0, p1 = mp.mpf(1), x
        for l in range(2, m+1): p0, p1 = p1, ((2*l-1)*x*p1 - (l-1)*p0)/l
        dp = m*(x*p1 - p0)/(x*x - 1); nodes.append(((x+1)/2, 1/((1 - x*x)*dp*dp)))
    return nodes
GQ = gauss(order); K = mp.mpc(complex(k).real, complex(k).imag)
def G(r): return mp.mpc(0, .25)*mp.hankel2(0, K*r)
def dG(r): return -mp.mpc(0, .25)*K*mp.hankel2(1, K*r)
panels_of = {}
for e in mesh.elements:
    for local, node in enumerate(e.node_ids): panels_of.setdefault(node, []).append((e, local))
def mpv(v): return [mp.mpf(float(v[0])), mp.mpf(float(v[1]))]
def entry(i, j):
    """(direct, weak) multiprecision values of W[i, j] for disjoint supports."""
    direct_sum = mp.mpc(0); weak_sum = mp.mpc(0)
    for eo, a in panels_of[i]:
        po, so, no = mpv(eo.p0), mpv(eo.p1 - eo.p0), mpv(eo.normal); lo = mp.mpf(float(eo.length))
        for es, b in panels_of[j]:
            ps, ss, ns = mpv(es.p0), mpv(es.p1 - es.p0), mpv(es.normal); ls = mp.mpf(float(es.length))
            nn = no[0]*ns[0] + no[1]*ns[1]; da = 1 if a == 1 else -1; db = 1 if b == 1 else -1   # d(phi)/dt on the reference panel
            acc_d = mp.mpc(0); acc_g = mp.mpc(0); acc_gpp = mp.mpc(0)
            for t, wt in GQ:
                x0, x1 = po[0] + t*so[0], po[1] + t*so[1]; fa = t if a == 1 else 1 - t
                for u, wu in GQ:
                    dx, dy = x0 - (ps[0] + u*ss[0]), x1 - (ps[1] + u*ss[1]); r = mp.sqrt(dx*dx + dy*dy); fb = u if b == 1 else 1 - u
                    g = G(r); gp = dG(r); A = (dx*no[0] + dy*no[1])/r; B = (dx*ns[0] + dy*ns[1])/r
                    acc_d += wt*wu*fa*fb*(-K*K*g*A*B + gp/r*(nn - 2*A*B)); acc_g += wt*wu*g; acc_gpp += wt*wu*fa*fb*g
            direct_sum += lo*ls*acc_d
            weak_sum += da*db*acc_g - K*K*nn*lo*ls*acc_gpp
    return direct_sum, weak_sum

cand = np.argwhere(eligible & (np.arange(N)[:, None] < np.arange(N)[None, :]))
ratio = dist[cand[:, 0], cand[:, 1]]/h
count = int(kw.get('pairs', 60))
if len(cand):
    # spread the sample over the whole range of separations, and always include the closest eligible pairs
    idx = np.argsort(ratio); pick = np.unique(np.concatenate((idx[:max(4, count//6)], idx[np.linspace(0, len(idx)-1, count).astype(int)])))
    rows = []
    t0 = time.perf_counter()
    for i, j in cand[pick]:
        d_ref, w_ref = entry(int(i), int(j)); sign = 1.
        rows.append((int(i), int(j), float(dist[i, j]/h), complex(d_ref), complex(w_ref), float(abs(d_ref - w_ref)/abs(d_ref))))
    rep['mp_seconds'] = time.perf_counter() - t0
    r = np.array([(a[2], a[5]) for a in rows]); ref = np.array([a[3] for a in rows]); ii = np.array([a[0] for a in rows]); jj = np.array([a[1] for a in rows])
    sign = 1. if np.sum(np.abs(weak[ii, jj] - ref)) < np.sum(np.abs(weak[ii, jj] + ref)) else -1.
    ref = sign*ref; rep['green_sign'] = sign
    def err(m): return np.abs(m[ii, jj] - ref)/np.abs(ref)
    ew, ed, es = err(weak), err(direct), err(scipy_w)
    rep.update(pairs=len(rows), identity_max_rel=float(r[:, 1].max()), separation_over_h=[float(r[:, 0].min()), float(r[:, 0].max())],
               weak_err=[float(np.median(ew)), float(ew.max())], direct_err=[float(np.median(ed)), float(ed.max())], scipy_err=[float(np.median(es)), float(es.max())],
               weak_err_times_h2_over_r2=float(np.max(ew/r[:, 0]**2)), table=[[int(a), int(b), float(c), float(d), float(e_), float(g_)] for a, b, c, d, e_, g_ in zip(ii, jj, r[:, 0], ew, ed, es)],
               entry_over_rowmax=[float(np.min(np.abs(ref)/np.max(np.abs(weak), axis=1)[ii])), float(np.max(np.abs(ref)/np.max(np.abs(weak), axis=1)[ii]))])
    # nearest eligible pairs: the size of the jump at the selection boundary
    near = r[:, 0] < r[:, 0].min() + 3
    rep['at_cutoff'] = dict(pairs=int(near.sum()), weak_err_max=float(ew[near].max()), direct_err_max=float(ed[near].max()), jump_max_rel=float(np.max(np.abs(weak[ii, jj] - direct[ii, jj])[near]/np.abs(ref[near]))))
# ---- numerical rank of the largest body-to-body block --------------------------------------
sizes = [s[1] for s in CASES[case]]; a0, a1 = 0, sizes[0]; b0, b1 = sizes[0], sizes[0] + sizes[1]
blk = eligible[a0:a1, b0:b1]
rep['block_fully_eligible'] = bool(blk.all())
def spectrum(m):
    s = np.linalg.svd(m[a0:a1, b0:b1], compute_uv=False); s = s/s[0]
    return dict(rank_1e_8=int((s > 1e-8).sum()), rank_1e_10=int((s > 1e-10).sum()), rank_1e_12=int((s > 1e-12).sum()), rank_1e_14=int((s > 1e-14).sum()), tail=float(s[-1]), s=[float(v) for v in s[:60]])
rep['spectrum_weak'] = spectrum(weak); rep['spectrum_direct'] = spectrum(direct); rep['spectrum_scipy'] = spectrum(scipy_w)
rep['block_weak_vs_direct_rel_fro'] = float(np.linalg.norm((weak - direct)[a0:a1, b0:b1])/np.linalg.norm(direct[a0:a1, b0:b1]))
open(out, 'w').write(json.dumps(rep))
print(json.dumps({k_: v for k_, v in rep.items() if k_ not in ('table',) and not k_.startswith('spectrum')}))
for name in ('spectrum_weak', 'spectrum_direct'): print(name, {k_: v for k_, v in rep[name].items() if k_ != 's'})
