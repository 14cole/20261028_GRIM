"""moved_tube.py: the bending term of the formula in flat_triangles.py, on long tubes with an impedance skin, against the exact series in two dimensions (exp(+jwt), k = 1).

A tube that grows by h is a skin that moves outward by h. With the field along the tube (TM) the current runs along it, with the
field across (TE) around it, so the bending term z/(jk) [(trace K) J.J - 2 J.K J] is +z/(jkR) J^2 and -z/(jkR) J^2.
"""
import numpy as np
from scipy.special import hankel2, h2vp, jv, jvp

PHI = np.linspace(0, 2 * np.pi, 720, endpoint=False)


def waves(a, z, along):
    n = np.arange(-int(a + 4 * a ** (1 / 3) + 14), int(a + 4 * a ** (1 / 3) + 14) + 1)
    if along:       # E + j z E' = 0
        c = -1j ** n * (jv(n, a) + 1j * z * jvp(n, a)) / (hankel2(n, a) + 1j * z * h2vp(n, a))
    else:           # z H + j H' ... : E_phi = -z H and E_phi = j H' (exp(+jwt), k = 1, H along the tube)
        c = -1j ** n * (jvp(n, a) - 1j * z * jv(n, a)) / (h2vp(n, a) - 1j * z * hankel2(n, a))
    return n, c


def far(a, z, along):
    n, c = waves(a, z, along)
    return (c * 1j ** n).sum()


def slope(a, z, along, bending=True):
    n, c = waves(a, z, along)
    turn = np.exp(1j * np.outer(PHI, n))
    if along:       # J_z = H_phi = E' / j
        current = turn @ ((1j ** n * jvp(n, a) + c * h2vp(n, a)) / 1j)
        change = turn @ (1j * n * (1j ** n * jvp(n, a) + c * h2vp(n, a)) / 1j)
        inside = current ** 2 - z ** 2 * current ** 2 + (z * change / a) ** 2 + bending * z / (1j * a) * current ** 2
        return -0.25j * inside.mean() * 2 * np.pi * a
    field = turn @ (1j ** n * jv(n, a) + c * hankel2(n, a))
    change = turn @ (1j * n * (1j ** n * jv(n, a) + c * hankel2(n, a)))
    inside = field ** 2 - (change / a) ** 2 - z ** 2 * field ** 2 - bending * z / (1j * a) * field ** 2
    return 0.25j * inside.mean() * 2 * np.pi * a


worst = 0.0
for a in (3.2, 9.6):
    for z in (0.0, 0.17j, 0.073 + 0.42j, 0.585 + 0.696j, 1.0):
        for along in (True, False):
            exact = (far(a + 1e-4, z, along) - far(a - 1e-4, z, along)) / 2e-4
            found, without = slope(a, z, along), slope(a, z, along, False)
            worst = max(worst, abs(found - exact) / abs(exact))
            print(f"radius {a:g}/k, impedance {z}, {'along' if along else 'around'}: exact {exact:.5f}, by the formula {found:.5f}, without the bending term {without:.5f}")
print("RIGHT" if worst < 1e-5 else "WRONG", f"(at most {worst:.0e} of the slope apart)")
