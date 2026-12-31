from b1 import *


# Perturb a vertex along an existing edge toward its neighbor.
def sliver(m, fraction):
    t = sphere(0.44, m)
    a, b = t[0, :2].copy()
    t[np.all(t == a, axis=2)] = b + (a - b) * fraction
    return t


def main():
    results = {}
    with open("data/precision.csv", "w") as f:
        print(
            "body,N,min_altitude_over_side,cond1_est,cond_times_u,max_J_error_relative,max_normwise_backward,max_dB_error",
            file=f,
        )
        for name, t, z, a in (
            [("metal" + str(m), sphere(0.44, m), None, 0.05) for m in [2, 4, 6, 8]]
            + [
                ("sliver" + str(i), sliver(3, 10.0**-i), None, 0.05)
                for i in [1, 2, 3, 4, 5, 6, 7, 8]
            ]
            + [
                ("singular", sphere(0.44568642829, 3), None, 0),
                ("loss", sphere(0.44, 6), (0.01 + 0.5j * eta) / eta, 0),
            ]
        ):
            g = Mesh(t).operators().incident(az)
            A, B = g.system(z, a)
            ref = solve(A, B)
            lu = la.lu_factor(A.astype("F"))
            inv, info = la.lapack.cgecon(lu[0], la.norm(A, 1))
            assert info == 0
            x = la.lu_solve(lu, B.astype("F")).astype(complex)
            test = db(g.field(x, z) * wave**2)
            r = db(g.field(ref, z) * wave**2)
            residual = B - A @ x
            back = np.max(
                la.norm(residual, np.inf, axis=0)
                / (
                    la.norm(A, np.inf) * la.norm(x, np.inf, axis=0)
                    + la.norm(B, np.inf, axis=0)
                )
            )
            du = np.max(la.norm(ref - x, axis=0) / la.norm(ref, axis=0))
            rec = x + la.lu_solve(lu, residual.astype("F"))
            change = abs(db(g.field(rec, z) * wave**2) - r)
            print(
                name,
                len(A),
                np.min(2 * g.area / g.L.max(axis=1) ** 2),
                1 / inv,
                2**-24 / inv,
                du,
                back,
                max(abs(test - r)),
                sep=",",
                file=f,
                flush=True,
            )
            results[name, freq, "complex64"] = test, r, change
    save("B6", results)
    plot(
        "B6",
        results,
        [(n, freq, 0, ["complex64"]) for n in ["sliver8", "singular", "loss"]],
    )


if __name__ == "__main__":
    main()
