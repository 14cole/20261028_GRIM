"""Separate the physical and auxiliary trace impedances. exp(-i omega t)."""

from check import Mesh, np, la, k, eta, db, mie, sphere, solve, pi
from disk import freq, wave, az, disk
from refs import refs, cases
from scipy.linalg.lapack import zgecon

Z0 = 0.01 + 1j * eta / 2


def system(g, z, zi):
    if zi is None:
        return g.system(z)
    z = np.broadcast_to(np.asarray(z, complex), (len(g.t),))
    m = np.bincount(g.idx.ravel(), weights=np.repeat(z != 0, 3)) == 2
    # Leave the PEC rows and magnetic termination as before.
    mask = z != 0
    a = mask * z * zi / (z + zi)
    b = mask / (z + zi)
    c = mask * (z - zi) / 2 / (z + zi)
    loc = (
        np.einsum("tqai,tqbi,q->tab", g.f, np.cross(g.normal[:, None, None], g.f), g.w)
        * g.area[:, None, None]
    )
    R = np.zeros_like(g.T)
    np.add.at(R, (g.idx[:, :, None], g.idx[:, None]), loc * c[:, None, None])
    A = g.T + g.weighted(a)
    D = g.T + g.weighted(b)
    K = g.K[:, m] + R[:, m]
    return np.block([[A, K], [-K.T, D[m][:, m]]]), np.vstack([g.B, g.D[m]])


def calc(g, z, zi):
    A, B = system(g, z, zi)
    norm = la.norm(A, 1)
    lu = la.lu_factor(A.T.copy().T, overwrite_a=True)
    rcond, info = zgecon(lu[0], norm)
    assert info == 0
    x = la.lu_solve(lu, B)
    return x, 1 / rcond, lu
