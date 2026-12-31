"""Split each triangle into four coplanar children, preserving the physical surface."""

from probes import probes, checks
from probe_test import recover
from traces import *
from report import save, plot
import gc


def run():
    t = sphere(0.44, 6)
    a, b, c = t.transpose(1, 0, 2)
    d, e, h = (a + b) / 2, (b + c) / 2, (c + a) / 2
    tt = np.concatenate(
        [np.stack(p, axis=1) for p in [(a, d, h), (d, b, e), (h, e, c), (d, e, h)]]
    )
    g = Mesh(tt)
    assert np.isclose(g.area.sum(), Mesh(t).area.sum(), rtol=1e-13)
    print("triangles, edges, longest side, area", len(tt), g.n, g.L.max(), g.area.sum())
    g.operators().incident(az)
    print("assembled", flush=True)
    z = Z0 / eta
    A, B = g.system(z)
    g.T = g.H = g.K = g.gram = None
    gc.collect()
    P, Q = checks(g, probes("sphere", 0.44))
    w = 0.01 * la.norm(A) / la.norm(P)
    norm = la.norm(A, 1)
    At = np.asfortranarray(A)
    del A
    lu = la.lu_factor(At, overwrite_a=True)
    print("cond1", 1 / zgecon(lu[0], norm)[0], flush=True)
    result = {}
    r = db(mie(0.44, z) * wave**2)
    for tag in ["original", "40 probes"]:
        x = la.lu_solve(lu, B) if tag == "original" else recover(lu, P, Q, B, w)
        y = db(g.field(x, z) * wave**2)
        print(tag, la.norm(P @ x - Q) / la.norm(Q))
        result["coplanar", 1.5, tag] = y, r, abs(r - db(mie(0.44, z, 52) * wave**2))
    save("deep/fixed", result)
    plot(
        "deep/fixed",
        result,
        [("coplanar", 1.5, p, ["original", "40 probes"]) for p in [0, 1]],
    )


if __name__ == "__main__":
    run()
