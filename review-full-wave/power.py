"""Audit any dissipation through the fictitious trace for a complete skin."""

from traces import *
import csv
from report import save, plot


def audit(g, z, zi, x):
    # h = eta H. Reconstruct the two traces implied by the impedance equations.
    J, M = np.split(x, 2)
    ext = (g.B.conj() * J + g.D.conj() * M).sum(axis=0).real
    phys = np.zeros_like(ext)
    aux = np.zeros_like(ext)
    for off in range(0, x.shape[1], 12):
        sl = slice(off, off + 12)
        currents = [np.einsum("tqai,tal->tqli", g.f, y[g.idx, sl]) for y in (J, M)]
        rj = np.cross(g.normal[:, None, None, :], currents[0])
        hp = (currents[1] - zi * rj) / (z + zi)
        hm = (currents[1] + z * rj) / (z + zi)
        for target, h, r in [(phys, hp, z.real), (aux, hm, zi.real)]:
            target[sl] = r * np.einsum("t,q,tqli->l", g.area, g.w, abs(h) ** 2)
    assert np.all(ext > 0)
    return ext, phys, aux


def run():
    res = {}
    with open("data/deep/power.csv", "w") as file:
        wr = csv.writer(file, lineterminator="\n")
        wr.writerow(
            [
                "body",
                "scheme",
                "az_deg",
                "pol",
                "extinction_scaled",
                "physical_scaled",
                "aux_scaled",
                "aux_over_extinction",
            ]
        )
        for body in ["sphere", "lossless", "disk"]:
            t = disk(0.12, 0.18, [Z0] * 4)[0] if body == "disk" else sphere(0.44, 6)
            g = Mesh(t).operators().incident(az)
            z = Z0 / eta if body != "lossless" else 0.5j
            for tag, zi in [("equal", z), ("phase", z - 0.1j), ("aux", z + 0.1)]:
                x, c, lu = calc(g, z, zi)
                ext, phys, aux = audit(g, z, zi, x)
                print(
                    body,
                    tag,
                    "physical, auxiliary fractions of extinction (min, max)",
                    np.min(phys / ext),
                    np.max(phys / ext),
                    np.min(aux / ext),
                    np.max(aux / ext),
                )
                for i, tup in enumerate(zip(ext, phys, aux, aux / ext)):
                    wr.writerow([body, tag, i // 2, ["HH", "VV"][i % 2], *tup])
                y = db(g.field(x, z) * wave**2)
                if body == "disk":
                    r = np.loadtxt("data/deep/disk3.txt")
                    u = abs(r - np.loadtxt("data/deep/disk2.txt"))
                else:
                    r = db(mie(0.44, z) * wave**2)
                    u = abs(r - db(mie(0.44, z, 52) * wave**2))
                res[body, freq, tag] = y, r, u
    save("deep/loss", res)
    plot(
        "deep/loss",
        res,
        [
            (n, freq, 1, ["equal", "phase", "aux"])
            for n in ["sphere", "lossless", "disk"]
        ],
    )


if __name__ == "__main__":
    run()
