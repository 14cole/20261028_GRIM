"""Interior extinction by least squares. Use unmodified physical and interior impedances."""

from traces import *
from mode import sample
from sweep import roots
from report import save, plot
import csv


def probes(body, r):
    if body == "disk":
        return np.array(
            [
                [0.0, y, b]
                for y in np.arange(-0.4, 0.401, 0.1)
                for b in np.arange(-0.4, 0.401, 0.1)
                if y * y + b * b < 0.185
            ]
        )
    j = np.arange(40)
    z = 1 - 2 * (j + 0.5) / len(j)
    phi = j * pi * (3 - np.sqrt(5))
    v = np.sqrt(1 - z * z)
    return (
        np.c_[z, v * np.cos(phi), v * np.sin(phi)]
        * 0.70
        * r
        * ([1.15, 1, 1] if body == "prolate" else 1)
    )


def checks(g, p):
    # P x = Einc, with P = [-T, K]. Same wavelength units as the surface matrix.
    d = p[:, None, None, :] - g.x
    l = la.norm(d, axis=-1)
    G = g.area[:, None] * g.w * np.exp(1j * k * l) / (4 * pi * l)
    grad = (G * (1j * k - 1 / l) / l)[..., None] * d
    T = 1j * (
        k * np.einsum("ptq,tqai->taip", G, g.f)
        + 2 / k * np.einsum("ptqi,ta->taip", grad, g.sc)
    )
    K = np.zeros_like(T)
    for i in range(3):
        K[:, :, i] = np.einsum(
            "ptq,tqa->tap", grad[..., (i + 1) % 3], g.f[..., (i + 2) % 3]
        ) - np.einsum("ptq,tqa->tap", grad[..., (i + 2) % 3], g.f[..., (i + 1) % 3])
    M = np.zeros((2 * g.n, 3, len(p)), complex)
    np.add.at(M, g.idx, -T)
    np.add.at(M, g.idx + g.n, K)
    P = M.transpose(2, 1, 0).reshape(-1, 2 * g.n)
    Q = (np.exp(-1j * k * p @ g.s.T)[:, None, :] * g.e.T[None]).reshape(-1, len(g.s))
    return P, Q


def run():
    z = Z0 / eta
    results = {}
    with open("data/deep/probes.csv", "w") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(
            [
                "body",
                "MHz",
                "alpha",
                "weight",
                "E_probe_error",
                "heldout_EH_error_13VV",
                "max_abs_error_dB",
                "miss",
            ]
        )
        for body, f in [
            ("sphere", 1500.0),
            ("prolate", 1500.0),
            ("disk", 1500.0),
            ("sphere", 1499.5),
            ("sphere", roots()[1]),
            ("lossless", 1500.0),
        ]:
            z = Z0 / eta if body != "lossless" else 0.5j
            r = 0.44 * f / 1500
            t = sphere(r, 6)
            if body == "prolate":
                t = t * [1.15, 1, 1]
            if body == "disk":
                t = disk(0.12, 0.18, [Z0] * 4)[0]
            if body in ("sphere", "lossless"):
                ref = db(mie(r, z) * (wave * 1500 / f) ** 2)
                u = abs(ref - db(mie(r, z, 52) * (wave * 1500 / f) ** 2))
            else:
                a, b = (2, 3) if body == "disk" else (48, 72)
                coarse, ref = [np.loadtxt(f"data/deep/{body}{j}.txt") for j in (a, b)]
                u = abs(coarse - ref)
            g = Mesh(t).operators().incident(az)
            A, B = g.system(z)
            P, Q = checks(g, probes(body, r))
            lu = la.lu_factor(A)
            # Minimum of ||Ax-B||^2 + weight^2 ||Px-Q||^2 via y=Ax.
            V = la.lu_solve(lu, P.T, trans=1).T
            C = V @ V.conj().T
            D = V @ B - Q
            p = (
                np.array([[0, 0, 0.62], [0.6, 0, 0], [0, 0.62, 0], [0.5, 0.5, 0.25]])
                * r
            )
            if body == "disk":
                p[:, 0] *= 0.12
            inc = (
                np.stack([g.e[27], g.b[27]])[:, None]
                * np.exp(-1j * k * (p @ g.s[27]))[None, :, None]
            )
            for alpha in [0, 0.01, 0.1, 1.0]:
                weight = alpha * la.norm(A) / la.norm(P)
                corr = (
                    V.conj().T
                    @ la.solve(C + np.eye(len(C)) / weight**2, D, assume_a="pos")
                    if alpha
                    else 0
                )
                x = la.lu_solve(lu, B - corr)
                y = db(g.field(x, z) * (wave * 1500 / f) ** 2)
                err = abs(y - ref)
                hold = la.norm(inc + sample(g, x[:, 27], p)) / la.norm(inc)
                E = la.norm(P @ x - Q) / la.norm(Q)
                row = [body, f, alpha, weight, E, hold, max(err), sum(err > 3)]
                w.writerow(row)
                out.flush()
                print(*row, flush=True)
                results[body, f / 1000, str(alpha)] = y, ref, u
    save("deep/probe_cuts", results)
    plot(
        "deep/probe_cuts",
        results,
        [
            (name, 1.5, 1, ["0", "0.01", "0.1"])
            for name in ["sphere", "prolate", "disk"]
        ],
    )


if __name__ == "__main__":
    run()
