"""Look between grid points near a discrete interior pole on each fixed RWG mesh."""

import numpy as np
import scipy.linalg as la
from dielectric_trial import sphere, disk, Mesh, impedance, eta, folder, trial


def locate(body):
    t = disk(0.12, 0.18, [1] * 4)[0] if body == "disk" else sphere(0.44, 4)

    def A(f):
        g = Mesh(t * (f / 1500)).operators().incident([0])
        return g.system(np.conj(impedance(f)) / eta)[0]

    rng = np.random.default_rng(361)
    center = 1450.0
    history = []
    for step in range(3):
        a = A(center)
        da = (A(center + 0.01) - a) / 0.01
        lu = la.lu_factor(a)
        # Eigenvalue of A^-1 dA/df with greatest modulus estimates
        # the nearest pole by the first derivative. Verify by direct solves.
        v = rng.normal(size=len(a))
        for i in range(10):
            y = la.lu_solve(lu, da @ v)
            value = np.vdot(v, y)
            v = y / la.norm(y)
        pole = center - 1 / value
        history.append([center, pole.real, pole.imag])
        center = pole.real
    np.savetxt(
        folder / f"locate_{body}.csv",
        history,
        delimiter=",",
        header="expansion_MHz,predicted_real_MHz,predicted_imag_MHz",
        comments="",
    )
    return round(float(center), 4)


if __name__ == "__main__":
    for body in ("sphere", "disk"):
        f = locate(body)
        print(body, f, flush=True)
        trial(body, f, "focus", 4 if body == "sphere" else 0.12, True, True)
    from dielectric_ref import compute

    assert body == "disk"
    for n in [40, 60]:
        compute(f, n)
    for f in (1325, 1350, 1450):
        compute(f, 90)
