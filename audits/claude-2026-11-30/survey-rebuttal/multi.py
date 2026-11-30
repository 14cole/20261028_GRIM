"""Probe-free multi-region direct Nystrom for 2-D bodies made of conductors and homogeneous materials, with junctions.

Body = list of chains (polyline, left region, right region); regions: 0 air, 1.. materials, PEC = -1.  The panel normal is
the right-hand normal of travel, so it points into the right region.
Unknowns on interface panels: u and psi~ = (1/(beta k0)) du/dn (beta = mu for TM, eps for TE); on conductor panels one of them.
Equations: for each region r and each node x on its boundary
    1/2 u(x) - sum_p s_p ( D_r[u_p](x) - beta_r k0 S_r[psi~_p](x) ) = u_inc(x) [r = air],   s_p = +1 if panel p's normal points into r.
No probe points and no hypersingular operator.  Singular at interior Dirichlet modes of the whole body at the air
wavenumber; `guard()` returns sigma_min of the air-side operator 1/2 - D_0 (a function of geometry and frequency only).
Layer quadrature: Codex's `layers` (audits/claude-2026-11-29/discretization-study/vendor/codex_coated.py).
exp(+i omega t), outgoing H0^(2); far field F = sum over air panels s w e^{ik z.d} (du/dn - i k (n.d) u)."""
import sys, time
from pathlib import Path
import numpy as np
from numpy.polynomial.legendre import legvander
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "claude-2026-11-29/discretization-study/vendor"))
import codex_coated as cc

PEC, C0 = -1, 299792458.0


def _segdist(a, b, c, d):
    """Distance between segments ab and cd."""
    def pt(p, q, r):
        v = r - q; t = np.clip(np.dot(p - q, v) / np.dot(v, v), 0, 1); return np.linalg.norm(p - q - t * v)
    def cross(u, v): return u[0] * v[1] - u[1] * v[0]
    r, s = b - a, d - c; den = cross(r, s)
    if abs(den) > 0:
        t, u = cross(c - a, s) / den, cross(c - a, r) / den
        if 0 <= t <= 1 and 0 <= u <= 1: return 0.0
    return min(pt(a, c, d), pt(b, c, d), pt(c, a, b), pt(d, a, b))


def place(chains, media, ghz, depth, rule=True, hw=0.5):
    """Geometry-only breakpoints (PLAN.md).  Returns panel starts, ends, left, right and a record of what the rule added."""
    lam0 = C0 / (ghz * 1e9); n_of = lambda r: 1.0 if r <= 0 else abs(np.sqrt(complex(media[r][0]) * complex(media[r][1])))
    edges = []
    for ic, (pts, left, right) in enumerate(chains):
        pts = [np.asarray(p, float) for p in pts]
        edges += [(a, b, left, right, ic) for a, b in zip(pts[:-1], pts[1:])]
    verts = np.unique(np.round(np.array([p for e in edges for p in e[:2]]), 12), axis=0)
    starts, ends, lefts, rights, cids = [], [], [], [], []; rec = dict(projections=0, facing_bisections=0)
    for ie, (a, b, left, right, ic) in enumerate(edges):
        L = np.linalg.norm(b - a); tau = (b - a) / L; h = hw * lam0 / max(n_of(left), n_of(right)); n = max(1, int(np.ceil(L / h))); piece = L / n
        grade = piece * 0.5 ** np.arange(1, depth + 1); s = [np.arange(n + 1) * piece, grade, L - grade]
        if rule:
            for V in verts:
                foot = float(np.dot(V - a, tau)); dist = float(np.linalg.norm(V - a - foot * tau))
                if 1e-12 < dist < 0.5 * piece and 1e-9 * L < foot < L * (1 - 1e-9):
                    m = int(np.ceil(np.log2(piece / dist))) + 2; g = piece * 0.5 ** np.arange(1, m + 1); x = np.r_[foot, foot - g, foot + g]
                    s.append(x[(x > 0) & (x < L)]); rec["projections"] += 1
        s = np.unique(np.concatenate(s)); s = s[np.r_[True, np.diff(s) > 1e-9]]; s[-1] = L      # merge breakpoints closer than 1 nm (GHOST's node tolerance)
        others = [(c, d) for j, (c, d, *_ ) in enumerate(edges) if j != ie and min(np.linalg.norm(c - a), np.linalg.norm(c - b), np.linalg.norm(d - a), np.linalg.norm(d - b)) > 1e-12]
        def emit(s0, s1, level):
            p, q = a + s0 * tau, a + s1 * tau
            if rule and level < 12 and others:
                g = min(_segdist(p, q, c, d) for c, d in others)
                if s1 - s0 > 2 * g and g > 0:
                    rec["facing_bisections"] += 1; mid = 0.5 * (s0 + s1); emit(s0, mid, level + 1); emit(mid, s1, level + 1); return
            starts.append(p); ends.append(q); lefts.append(left); rights.append(right); cids.append(ic)
        for s0, s1 in zip(s[:-1], s[1:]): emit(s0, s1, 0)
    return np.array(starts), np.array(ends), np.array(lefts), np.array(rights), rec, np.array(cids)


def _mesh(starts, ends, order):
    delta = ends - starts; lengths = np.linalg.norm(delta, axis=1); pn = np.column_stack((delta[:, 1], -delta[:, 0])) / lengths[:, None]
    t, w = cc._gauss(order); z = (starts[:, None, :] + t[:, None] * delta[:, None, :]).reshape(-1, 2); owner = np.repeat(np.arange(len(starts)), order)
    return cc.Mesh(starts, ends, lengths, pn, z, (lengths[:, None] * w).ravel(), pn[owner], t, owner, order, np.linalg.inv(legvander(2 * t - 1, order - 1)))


class Problem:
    def __init__(self, chains, media, ghz, order, depth, rule=True, near_order=32, hw=0.5, only_air=False):
        t0 = time.perf_counter(); self.k0 = 2 * np.pi * ghz * 1e9 / C0; self.media, self.order = media, order
        st, en, self.left, self.right, self.placement, _ = place(chains, media, ghz, depth, rule, hw)
        self.mesh = m = _mesh(st, en, order); self.npan = len(st); p = order; self.n = len(m.z)
        self.regions = sorted((set(self.left) | set(self.right)) - {PEC})
        self.ops = {}
        for r in ([0] if only_air else self.regions):
            pan = np.where((self.left == r) | (self.right == r))[0]; sub = _mesh(st[pan], en[pan], order)
            eps, mu = (1.0, 1.0) if r == 0 else media[r]; k = self.k0 * np.sqrt(complex(eps) * complex(mu))
            S, D = cc.layers(sub, sub.z, k, near_order, sub.owner, np.tile(sub.t, len(pan)))
            self.ops[r] = (pan, np.where(self.right[pan] == r, 1.0, -1.0), S, D, complex(eps), complex(mu))
        self.assembly_s = time.perf_counter() - t0

    def guard(self):
        pan, s, S, D, *_ = self.ops[0]; A = 0.5 * np.eye(D.shape[0]) - D * np.repeat(s, self.order)[None, :]
        w = np.sqrt(np.repeat(self.mesh.lengths[pan], self.order) * np.tile(cc._gauss(self.order)[1], len(pan)))
        return float(np.linalg.svd(w[:, None] * A / w[None, :], compute_uv=False)[-1])

    def solve(self, pol, angles_deg):
        t0 = time.perf_counter(); p, m, k0 = self.order, self.mesh, self.k0; pec = (self.left == PEC) | (self.right == PEC)
        has_u = np.repeat(~pec | (pol == "TE"), p); has_q = np.repeat(~pec | (pol == "TM"), p)
        iu = np.where(has_u, np.cumsum(has_u) - 1, -1); nu = int(has_u.sum()); iq = np.where(has_q, nu + np.cumsum(has_q) - 1, -1); N = nu + int(has_q.sum())
        a = np.deg2rad(angles_deg); d = np.array([np.cos(a), np.sin(a)]); A = np.zeros((N, N), complex); B = np.zeros((N, len(a)), complex); row = 0
        for r in self.regions:
            pan, s, S, D, eps, mu = self.ops[r]; beta = mu if pol == "TM" else eps
            nodes = (pan[:, None] * p + np.arange(p)).ravel(); sc = np.repeat(s, p); nr = len(nodes); rows = slice(row, row + nr); R = np.arange(row, row + nr)
            cu, cq = iu[nodes], iq[nodes]
            mu_, mq_ = cu >= 0, cq >= 0
            A[rows, cu[mu_]] += -(D * sc[None, :])[:, mu_]
            A[R[mu_], cu[mu_]] += 0.5
            A[rows, cq[mq_]] += (beta * k0 * S * sc[None, :])[:, mq_]
            if r == 0: B[rows] = np.exp(1j * k0 * m.z[nodes] @ d)
            row += nr
        if row != N: raise RuntimeError(f"{row} equations for {N} unknowns: the chains do not bound closed regions")
        x = np.linalg.solve(A, B); self.cond = float(np.linalg.cond(A, 1)) if N <= 6000 else float("nan")
        pan, s, *_ = self.ops[0]; nodes = (pan[:, None] * p + np.arange(p)).ravel(); sc = np.repeat(s, p)[:, None]
        z, w, nd = m.z[nodes], m.weights[nodes][:, None], m.normal[nodes] @ d
        u = np.where((iu[nodes] >= 0)[:, None], x[np.maximum(iu[nodes], 0)], 0); q = np.where((iq[nodes] >= 0)[:, None], x[np.maximum(iq[nodes], 0)], 0)
        F = np.sum(sc * w * np.exp(1j * k0 * z @ d) * (k0 * q - 1j * k0 * nd * u), axis=0)
        self.unknowns = N; self.solve_s = time.perf_counter() - t0
        return F


def run(chains, media, ghz, order, depth, angles_deg, rule=True, near_order=32, hw=0.5):
    pr = Problem(chains, media, ghz, order, depth, rule, near_order, hw); f = {pol: pr.solve(pol, angles_deg) for pol in ("TE", "TM")}
    return f, dict(order=order, depth=depth, panels=pr.npan, unknowns=pr.unknowns, assembly_s=pr.assembly_s, condition_1=pr.cond, **pr.placement)


def air_sigma(chains, media, ghz, order=6, depth=6):
    """Geometry-only resonance guard: sigma_min of the air-side operator on the body's outer boundary."""
    return Problem(chains, media, ghz, order, depth, only_air=True).guard()


# ---- GHOST geometry text from the same chain description -------------------------------------------------------
def geo(chains, media, density=20, fixed=None, ghz=None, rule=True):
    """Chains -> GHOST .geo text.  Left of travel is air for TYPE 2/3, the material for TYPE 4, POS for TYPE 5.
    fixed = (panel length in local wavelengths, depth): one primitive per panel of the placement rule at `ghz`."""
    lines = ["Title: survey rebuttal fixture"]
    if fixed: st, en, _, _, _, cid = place(chains, media, ghz, fixed[1], rule, fixed[0])
    for i, (pts, left, right) in enumerate(chains):
        if PEC in (left, right):
            other = right if left == PEC else left; kind, pos, neg = (2, 0, 0) if other == 0 else (4, other, 0); flip = left == PEC
        elif 0 in (left, right): kind, pos, neg = 3, (right if left == 0 else left), 0; flip = right == 0
        else: kind, pos, neg, flip = 5, left, right, False
        segs = list(zip(st[cid == i], en[cid == i])) if fixed else [(np.asarray(a, float), np.asarray(b, float)) for a, b in zip(pts[:-1], pts[1:])]
        if flip: segs = [(b, a) for a, b in reversed(segs)]
        lines += [f"Segment: chain{i} {kind}", f"properties: {kind} {1 if fixed else -int(density)} 0 {pos} {neg}"]
        lines += [" ".join(f"{v:.17g}" for v in (*a, *b)) for a, b in segs]
    lines += ["IBCS_Resistances:", "", "Dielectrics:"]
    for i, (e, mu) in sorted(media.items()):
        e, mu = complex(e), complex(mu); lines.append(f"{i} {e.real:.17g} {e.imag:.17g} {mu.real:.17g} {mu.imag:.17g}")
    return "\n".join(lines) + "\n"
