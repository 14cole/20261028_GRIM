"""Decompose the edge-on far field for fixed incidence by rotating only reception."""

import csv
from pathlib import Path

from check import Mesh, db, k, np, pi, solve
from disk import az, disk, wave
from outgoing import z

path = Path("data/exterior")


def receive(g, x):
    phi = np.arange(48) * 2 * pi / 48
    s = np.c_[0 * phi, np.cos(phi), np.sin(phi)]
    h = np.tile([-1.0, 0, 0], (len(s), 1))
    e = np.stack([h, np.cross(s, h)], axis=1)
    b = np.cross(-s[:, None], e)
    phase = np.exp(-1j * k * (g.x @ s.T)) * g.w[None, :, None] * g.area[:, None, None]
    out = np.zeros((len(s), 2), complex)
    for y, q in zip(np.split(x, 2), [e, -b]):
        current = np.einsum("tqai,taj->tqij", g.f, y[g.idx])
        out += 0.5j * np.einsum("tqij,tql,lji->lj", current, phase, q, optimize=True)
    assert np.allclose(4 * pi * abs(out[0]) ** 2, g.field(x, z))
    a = np.fft.fft(out, axis=0) / len(s)
    return np.vstack([a[0], a[1:12] + a[-1:-12:-1]])


def run():
    with open(path / "rwg_modes.csv", "w") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(
            [
                "case",
                "max_edge_lambda",
                "triangles",
                "m",
                "pol",
                "real",
                "imag",
                "total_dBsm",
            ]
        )
        for step, rim in [
            (0.12, False),
            (0.12, True),
            (0.085, False),
            (0.066, False),
            (0.066, True),
        ]:
            t, _ = disk(step, 0.18, [z] * 4, rim=rim)
            g = Mesh(t).operators().incident(az)
            x = solve(*g.system(z))
            y = db(g.field(x, z) * wave**2)
            label = str(step) + (" rim" if rim else "")
            np.savetxt(path / ("rwg_" + label + ".tmp"), y)
            g.incident([90])
            f = receive(g, x[:, 180:182])
            levels = y[180:182]
            print(step, rim, len(t), levels, np.round(f[:7, 1], 4), flush=True)
            for m, ff in enumerate(f):
                for p, pol in enumerate(("HH", "VV")):
                    writer.writerow(
                        [
                            str(step) + (" rim" if rim else ""),
                            g.L.max(),
                            len(t),
                            m,
                            pol,
                            ff[p].real,
                            ff[p].imag,
                            levels[p],
                        ]
                    )


if __name__ == "__main__":
    run()
