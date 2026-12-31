from refs import *
from report import save, plot
from scipy.optimize import minimize_scalar
from scipy.linalg.lapack import zgecon

shares = [0, 1, 2, 5, 10, 20, 50]


def cond(A):
    return 1 / zgecon(la.lu_factor(A)[0], la.norm(A, 1))[0]


def interior(g, pts):
    # -E_scat = E_inc at selected interior probes, sampled with the 7-point rule
    w = g.area[:, None] * g.w
    r = pts[:, None, None, :] - g.x
    d = la.norm(r, axis=-1)
    G = np.exp(1j * k * d) * w / (4 * pi * d)
    grad = r * ((1j * k - 1 / d) * G / d)[..., None]
    local = -1j * (
        k * np.einsum("ptq,tqai->itap", G, g.f)
        + 2 / k * np.einsum("ptqi,ta->itap", grad, g.sc)
    )
    P = np.zeros((g.n, len(pts), 3), complex)
    np.add.at(P, g.idx, local.transpose(1, 2, 3, 0))
    P = P.reshape(g.n, -1).T
    Q = (np.exp(-1j * k * pts @ g.s.T)[:, None, :] * g.e.T[None]).reshape(
        len(pts) * 3, -1
    )
    scale = 0.1 * la.norm(g.T) / la.norm(P)
    A = np.vstack([g.T, scale * P])
    B = np.vstack([g.B, scale * Q])
    q, r = la.qr(A, mode="economic")
    return g.field(la.solve_triangular(r, q.conj().T @ B))


def main():
    res = {}

    def f(r):
        return 1 / cond(Mesh(sphere(r, 3)).operators().T)

    r0 = minimize_scalar(
        f, bounds=(0.439, 0.456), method="bounded", options={"xatol": 1e-9}
    ).x
    print("r0", r0)
    with open("data/B1_condition.csv", "w") as out:
        print("GHz,electrical_radius,MFIE_pct,estimated_condition_1", file=out)
        for mhz in [-1, -0.2, -0.1, -0.05, 0, 0.05, 0.1, 0.2, 1]:
            fr = freq + mhz * 0.001
            r = r0 * fr / freq
            w = c0 / fr / 1e9
            g = Mesh(sphere(r, 3)).operators().incident(az)
            ref = db(mie(r) * w * w)
            u = abs(db(mie(r, 0, 52) * w * w) - ref)
            for a in shares:
                print(fr, r, a, cond(g.system(alpha=0.01 * a)[0]), sep=",", file=out)
                res["sphere", fr, str(a) + "%"] = (
                    db(g.solve(alpha=0.01 * a) * w * w),
                    ref,
                    u,
                )
            pts = np.r_[np.zeros((1, 3)), 0.45 * r * np.eye(3), -0.45 * r * np.eye(3)]
            res["sphere", fr, "7 probes"] = db(interior(g, pts) * w * w), ref, u
    for name in ["thick", "thin"]:
        th, z = cases[name]
        ref, u = refs(name)
        for h in [0.19, 0.12]:
            t, _ = disk(h, th, z)
            g = Mesh(t).operators().incident(az)
            print(name, h, g.L.max(), g.n)
            for a in shares:
                res[name + str(h), freq, str(a) + "%"] = (
                    db(g.solve(alpha=0.01 * a) * wave**2),
                    ref,
                    u,
                )
            pts = np.array(
                [[0, y, b] for y in [-0.24, 0, 0.24] for b in [-0.24, 0, 0.24]]
            )
            res[name + str(h), freq, "9 probes"] = (
                db(interior(g, pts) * wave**2),
                ref,
                u,
            )
    save("B1", res)
    plot(
        "B1",
        res,
        [
            ("sphere", freq, 0, ["0%", "1%", "5%", "7 probes"]),
            ("thick0.19", freq, 0, ["1%", "5%", "50%"]),
            ("thin0.19", freq, 1, ["1%", "5%", "50%"]),
        ],
    )


if __name__ == "__main__":
    main()
