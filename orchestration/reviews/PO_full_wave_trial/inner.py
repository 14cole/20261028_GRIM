"""False resonances of a closed metal body in the electric field equation, with my own solver (mom.py's kernel).
poles(MESH, GHZ): where they lie (complex frequencies), what each does to every look, and what demanding E = 0 at points inside does to them."""
import ctypes, math, sys, time, numpy as np
import places; import mom
from scipy.linalg import lu_factor, lu_solve
from scipy.sparse.linalg import eigs, LinearOperator
from looks import looks_of, az, el, TURN, dB
C0 = mom.C0; p_ = lambda a, t: a.ctypes.data_as(ctypes.POINTER(t))
class Body:
    def __init__(s, t):
        """The unknowns of a closed mesh, as in mom.py."""
        pts, c = np.unique(np.round(t.reshape(-1, 3) / 1e-8).astype(np.int64), axis=0, return_inverse=True); c = c.reshape(-1, 3); P = np.zeros((len(pts), 3)); P[c.ravel()] = t.reshape(-1, 3); s.tri = np.ascontiguousarray(P[c])
        sides = np.sort(np.stack([c[:, [1, 2]], c[:, [2, 0]], c[:, [0, 1]]], 1).reshape(-1, 2), axis=1); _, e, u = np.unique(sides, axis=0, return_inverse=True, return_counts=True); e = e.ravel(); assert (u == 2).all(), 'open'
        s.N = len(u); s.M = len(t); first = np.zeros(len(u), int); first[e[::-1]] = np.arange(len(e))[::-1]; sign = np.where(first[e] == np.arange(len(e)), 1., -1.); L = np.linalg.norm(s.tri[:, [1, 2, 0]] - s.tri[:, [2, 0, 1]], axis=2).ravel(); s.loc = e.astype(np.int64); s.sg = sign * L
    def Z(s, ghz, threads=4):
        U = np.zeros((s.N, s.N), complex); mom._l.fill(ctypes.c_long(s.M), p_(s.tri, ctypes.c_double), p_(s.loc, ctypes.c_long), p_(s.sg, ctypes.c_double), ctypes.c_long(s.N), ctypes.c_double(2 * math.pi * ghz * 1e9 / C0), U.ctypes.data_as(ctypes.c_void_p), ctypes.c_int(threads))
        for i in range(0, s.N, 512):           # U + U.T in place
            j = min(s.N, i + 512); d = U[i:j, i:j]; U[i:j, i:j] = d + d.T; a = U[i:j, j:] + U[j:, i:j].T; U[i:j, j:] = a; U[j:, i:j] = a.T
        return U
    def points(s):
        B = np.array([[.108103018168070, .445948490915965, .445948490915965], [.445948490915965, .108103018168070, .445948490915965], [.445948490915965, .445948490915965, .108103018168070], [.816847572980459, .091576213509771, .091576213509771], [.091576213509771, .816847572980459, .091576213509771], [.091576213509771, .091576213509771, .816847572980459]]); return np.einsum('ga,max->mgx', B, s.tri), np.array([.223381589678011] * 3 + [.109951743655322] * 3)
    def rhs(s, ghz, looks, e):
        k = 2 * math.pi * ghz * 1e9 / C0; q, W = s.points(); V = np.zeros((s.N, len(looks)), complex); loc, sg = s.loc.reshape(-1, 3), s.sg.reshape(-1, 3)
        for i in range(0, len(looks), 64):
            w = np.exp(1j * k * np.einsum('mgx,lx->mgl', q, looks[i:i + 64])) * W[None, :, None]
            for a in range(3): np.add.at(V, (loc[:, a], slice(i, i + 64)), .5 * sg[:, a][:, None] * np.einsum('mgl,mgx,lx->ml', w, q - s.tri[:, a][:, None], e[i:i + 64]))
        return V
    def inside(s, ghz, places):
        """Rows L(f_n) at each place: (3 places, N). With the solution x the field there is E_inc - rows @ x."""
        k = 2 * math.pi * ghz * 1e9 / C0; q, W = s.points(); out = np.zeros((len(places), 3, s.N), complex); loc, sg = s.loc.reshape(-1, 3), s.sg.reshape(-1, 3)
        for i, p in enumerate(places):
            d = p - q; R = np.linalg.norm(d, axis=2); G = np.exp(-1j * k * R) / R * W; dG = -(1 + 1j * k * R)[..., None] * (G / R ** 2)[..., None] * d; charge = dG.sum(1) / k ** 2
            for a in range(3):
                x = sg[:, a][:, None] * (.5 * np.einsum('mg,mgx->mx', G, q - s.tri[:, a][:, None]) + charge)
                for c in range(3): out[i, c] += np.bincount(loc[:, a], x[:, c].real, s.N) + 1j * np.bincount(loc[:, a], x[:, c].imag, s.N)
        return out.reshape(-1, s.N) / (4 * math.pi)          # the matrix has 1 / 4 pi in it
def inner_places(t, count, seed=1, off=.45):
    """Places inside the round body: at most ``off`` of the least radius of the skin around them from the axis z."""
    rng = np.random.default_rng(seed); r = np.hypot(t[..., 0], t[..., 1]).ravel(); z = t[..., 2].ravel(); lo, hi = z.min(), z.max(); out = []
    while len(out) < count:
        h = rng.uniform(lo, hi); near = np.abs(z - h) < .02 * (hi - lo); R = np.median(np.sort(r[near])[:max(3, near.sum() // 4)]) if near.any() else 0
        if min(h - lo, hi - h) < .03 * (hi - lo) or R <= 0: continue
        a = rng.uniform(0, 2 * np.pi); x = off * R * math.sqrt(rng.uniform()); out.append((x * math.cos(a), x * math.sin(a), h))
    return np.array(out)
