"""Resolve a near-null source by directly integrating its fields away from the mesh."""

from traces import *
from scipy.special import sph_harm_y
import csv


def sample(g, x, pts):
    amp = np.zeros((2, len(pts), 3), complex)
    src = [np.einsum("tqai,ta->tqi", g.f, y[g.idx]) for y in np.split(x, 2)]
    div = [2 * np.sum(g.sc * y[g.idx], axis=1) for y in np.split(x, 2)]
    for offset in range(0, len(pts), 48):
        sl = slice(offset, offset + 48)
        dr = pts[sl, None, None, :] - g.x
        d = la.norm(dr, axis=-1)
        G = np.exp(1j * k * d) * g.area[None, :, None] * g.w / (4 * pi * d)
        grad = dr * ((1j * k - 1 / d) * G / d)[..., None]
        for q in range(2):
            T = 1j * (
                k * np.einsum("ptq,tqi->pi", G, src[q])
                + np.einsum("ptqi,t->pi", grad, div[q]) / k
            )
            K = np.cross(grad, src[q]).sum(axis=(1, 2))
            amp[q, sl] += T
            amp[1 - q, sl] += (-1) ** q * K
    return amp


def measure(g, v, factor):
    # 20 point Gauss in cos theta by 39 uniform longitudes
    z, w = np.polynomial.legendre.leggauss(20)
    theta, phi = np.meshgrid(np.arccos(z), np.arange(39) * 2 * pi / 39)
    theta, phi = theta.ravel(), phi.ravel()
    w = np.tile(w, 39) * 2 * pi / 39
    u = np.stack(
        [np.sin(theta) * np.cos(phi), np.sin(theta) * np.sin(phi), np.cos(theta)],
        axis=1,
    )
    fields = sample(g, v, u * 0.44 * factor)
    radial = np.einsum("qpi,pi->qp", fields, u)
    power = np.sum(abs(fields) ** 2 * w[None, :, None]) / (4 * pi)
    spec = []
    for n in range(1, 14):
        Y = sph_harm_y(n, np.arange(-n, n + 1)[:, None], theta, phi)
        spec.append(np.sum(abs((radial * w) @ Y.conj().T) ** 2, axis=1))
    spec = np.array(spec)
    return np.sqrt(power), spec / spec.sum()


def examine():
    g = Mesh(sphere(0.44, 6)).operators().incident([13])
    z = Z0 / eta
    x, c, lu = calc(g, z, None)
    # Dominant subspace of inverse via power iteration with A and A* solves.
    v = x[:, 1] / la.norm(x[:, 1])
    for _ in range(15):
        v = la.lu_solve(lu, la.lu_solve(lu, v, trans=2))
        v = v / la.norm(v)
    A, B = g.system(z)
    print(
        "relative AV",
        la.norm(A @ v) / la.norm(A, 1),
        "overlap with excited current",
        abs(np.vdot(v, x[:, 1])) ** 2 / la.norm(x[:, 1]) ** 2,
    )
    with open("data/deep/modes.csv", "w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "r/a",
                "rms_combined_field",
                "degree",
                "radial_E_power_fraction",
                "radial_H_power_fraction",
            ]
        )
        for factor in [0.7, 0.82, 1.18, 1.3, 1.6]:
            p, s = measure(g, v, factor)
            print(
                "radius",
                factor,
                "rms",
                p,
                "TE peak",
                s[:, 1].argmax() + 1,
                s[:, 1].max(),
                "TM peak",
                s[:, 0].argmax() + 1,
                s[:, 0].max(),
            )
            for n, (e, h) in enumerate(s, 1):
                out.writerow([factor, p, n, e, h])
    for zi in [None, 1, z + 0.1]:
        x, c, lu = calc(g, z, zi)
        s = np.array([[0, 0, 0.7], [0.7, 0, 0], [0, 0.7, 0], [0.5, 0.5, 0.25]]) * 0.44
        y = sample(g, x[:, 1], s)
        inc = (
            np.stack([g.e[1], g.b[1]])[:, None]
            * np.exp(-1j * k * (s @ g.s[1]))[None, :, None]
        )
        print("zi", zi, "inside E,H relative residual", la.norm(y + inc) / la.norm(inc))


if __name__ == "__main__":
    examine()
