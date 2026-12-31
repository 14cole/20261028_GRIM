"""Hold alpha fixed. Verify the low-rank formula, single precision and probe coverage."""

from probes import checks, probes
from traces import *
from report import save, plot
from mode import sample
from sweep import roots
import csv


def recover(lu, P, Q, B, w):
    V = la.lu_solve(lu, P.T.astype(lu[0].dtype), trans=1).T.astype(complex)
    C = V @ V.conj().T + np.eye(len(V)) / w**2
    y = B - V.conj().T @ la.solve(C, V @ B - Q, assume_a="pos")
    return la.lu_solve(lu, y.astype(lu[0].dtype)).astype(complex)


def run():
    results = {}
    z = Z0 / eta
    with open("data/deep/probe_sweep.csv", "w") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(
            [
                "MHz",
                "ref_dBsm",
                "probe_dBsm",
                "diff_dB",
                "max_error_dB",
                "miss",
                "weak_miss",
                "max_E_probe_residual",
            ]
        )
        for mhz in np.loadtxt(
            "data/deep/sweep.csv", delimiter=",", skiprows=1, usecols=0
        )[::2]:
            r = 0.44 * mhz / 1500
            L = wave * 1500 / mhz
            g = Mesh(sphere(r, 6)).operators().incident(az)
            A, B = g.system(z)
            lu = la.lu_factor(A)
            points = probes("sphere", r)
            P, Q = checks(g, points)
            wt = 0.01 * la.norm(A) / la.norm(P)
            x = recover(lu, P, Q, B, wt)
            y = db(g.field(x, z) * L**2)
            ref = db(mie(r, z) * L**2)
            u = abs(db(mie(r, z, 52) * L**2) - ref)
            results["sphere", mhz / 1000, "40 probes"] = y, ref, u
            err = y - ref
            row = [
                mhz,
                ref,
                y[27],
                err[27],
                max(abs(err)),
                sum(abs(err) > 3),
                0,
                max(la.norm(P @ x - Q, axis=0) / la.norm(Q, axis=0)),
            ]
            print(*row, flush=True)
            w.writerow(row)
            out.flush()
            if mhz == 1500:
                # Verify P against direct fields and test independent QR at 13 VV.
                i = 27
                assert np.allclose(
                    P @ x[:, i], -sample(g, x[:, i], points)[0].ravel(), atol=1e-9
                )
                stacked = np.vstack([A, wt * P])
                target = np.r_[B[:, i], wt * Q[:, i]]
                q, t = la.qr(stacked, mode="economic", overwrite_a=True)
                xx = la.solve_triangular(t, q.conj().T @ target)
                print("relative QR difference", la.norm(xx - x[:, i]) / la.norm(xx))
                assert la.norm(xx - x[:, i]) < 1.0e-7 * la.norm(xx)
                for label, p in [
                    ("center", np.zeros((1, 3))),
                    ("12 probes", probes("sphere", r)[::3][:12]),
                    ("single", points),
                ]:
                    pi0, qi = checks(g, p)
                    fac = la.lu_factor(A.astype("F")) if label == "single" else lu
                    xx = recover(fac, pi0, qi, B, 0.01 * la.norm(A) / la.norm(pi0))
                    yy = db(g.field(xx, z) * L**2)
                    results["sphere", 1.5, label] = yy, ref, u
                    print(label, max(abs(yy - ref)), sum(abs(yy - ref) > 3))
                a, b = [np.loadtxt(f"data/deep/ball{m}.txt") for m in [48, 72]]
                results["sphere GHOST", 1.5, "40 probes"] = y, b, abs(b - a)
                y0 = db(g.field(la.lu_solve(lu, B), z) * L**2)
                results["sphere GHOST", 1.5, "original"] = y0, b, abs(b - a)
    save("deep/coverage", results)
    plot(
        "deep/coverage",
        results,
        [
            ("sphere GHOST", 1.5, 1, ["original", "40 probes"]),
            ("sphere", 1.5, 1, ["center", "12 probes", "40 probes"]),
        ],
    )


if __name__ == "__main__":
    run()
