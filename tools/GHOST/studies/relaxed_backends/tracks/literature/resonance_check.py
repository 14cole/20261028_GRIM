"""Point skeletons on a closed contour near an interior Dirichlet eigenvalue (k a = 2.404826).

A closed sub-body (circle, radius a) carries combined sources S+g*D. Targets are outside.
(A) represent the exterior field of those sources by MONOPOLES at skeleton nodes of the contour
    (kernel-independent 'point skeleton' reuse) - least squares, residual and coefficient size;
(B) interpolative decomposition of the actual combined columns, same nodes budget;
(C) recover an incoming field's trace AND normal derivative on the contour from its trace only
    (row skeletons that sample u but not du/dn), against sampling both.
Everything is compared for double and single precision."""
import json, sys
import numpy as np, scipy.linalg as la
from scipy.special import hankel2
a, n = 1., 160
t = 2*np.pi*np.arange(n)/n; X = a*np.c_[np.cos(t), np.sin(t)]; nu = X/a; h = 2*np.pi*a/n
def S(k, T, Y): return -.25j*hankel2(0, k*np.hypot(*(T[:, None]-Y[None]).transpose(2, 0, 1)))
def D(k, T, Y, NY):
    d = T[:, None]-Y[None]; r = np.hypot(d[..., 0], d[..., 1])
    return -(.25j*k*hankel2(1, k*r))*(d*NY[None]).sum(-1)/r
def Kp(k, T, NT, Y):
    d = T[:, None]-Y[None]; r = np.hypot(d[..., 0], d[..., 1])
    return (.25j*k*hankel2(1, k*r))*(d*NT[:, None]).sum(-1)/r
tt = 2*np.pi*(np.arange(240)+.3)/240; ring = 1.5*a*np.c_[np.cos(tt), np.sin(tt)]
def lsq(A, B, tol):
    U, s, V = la.svd(A, full_matrices=False); q = s > tol*s[0]
    C = V[q].conj().T@((U[:, q].conj().T@B)/s[q, None])
    return float(la.norm(A@C-B, 2)/la.norm(B, 2)), float(np.abs(C).max())
res = []
for ka in (2.0, 2.35, 2.40, 2.4047, 2.404825, 2.5, 3.0, 3.8317, 10.17346813506, 10.3):
    k = ka/a; g = 1/(1j*k)
    C = (S(k, ring, X)+g*D(k, ring, X, nu))*h; M = S(k, ring, X)*h
    row = dict(ka=ka)
    row['A_double_resid'], row['A_double_coef'] = lsq(M, C, 1e-14)
    row['A_1e-7_resid'], row['A_1e-7_coef'] = lsq(M, C, 1e-7)
    Q, Rr, piv = la.qr(C, mode='economic', pivoting=True); d = np.abs(np.diag(Rr)); r = int((d > 1e-7*d[0]).sum())
    T = la.solve_triangular(Rr[:r, :r], Rr[:r, r:]); row['B_rank'], row['B_coef'] = r, float(np.abs(T).max())
    E = C[:, piv[r:]]-C[:, piv[:r]]@T; row['B_resid'] = float(la.norm(E, 2)/la.norm(C, 2))
    U = S(k, X, ring); V = Kp(k, X, nu, ring)/k           # incoming fields from sources on the ring
    both = np.vstack((U, V))
    # rows of V from rows of U: V ~ Z U
    row['C_trace_only_resid'], row['C_trace_only_coef'] = lsq(U.T, V.T, 1e-7)
    combined = U+V/1j                                      # Robin sample du/dn - ik u type
    row['C_robin_resid'], row['C_robin_coef'] = lsq(combined.T, both.T, 1e-7)
    # single layer proxy circle for incoming fields (no resonance expected): columns = proxy ring
    res.append(row); print(' '.join('%s=%.3g' % kv for kv in row.items()))
json.dump(res, open(sys.argv[1], 'w'), indent=1)
