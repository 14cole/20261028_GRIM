"""Compare complex disk harmonics at the same frequencies. Material held fixed."""

import csv

from check import Mesh, solve
from components import path, receive
from disk import disk as triangulate
from outgoing import disk, np, solution, z


def modes(mhz, levels=5):
    t, w, s = disk(L=levels)
    t[:, :2] *= mhz / 1500
    s[:, :2] *= mhz / 1500
    return solution(t, w, s, angles=np.array([90]), modes=5)


def rwg(mhz):
    t, _ = triangulate(0.12, 0.18, [z] * 4)
    g = Mesh(t * (mhz / 1500)).operators().incident([90])
    return receive(g, solve(*g.system(z)))


def run():
    with open(path / "disk_scan.csv", "w") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["MHz", "method", "m", "pol", "real", "imag"])
        for mhz in [
            1500,
            1499,
            1501,
            1497,
            1503,
            1490,
            1510,
            1470,
            1530,
            1495,
            1505,
            1480,
            1520,
        ]:
            for name, f in [("rings", modes(mhz)), ("RWG", rwg(mhz))]:
                print(mhz, name, np.round([f[1, 1], f[4, 0]], 4), flush=True)
                for m, y in enumerate(f[:5]):
                    for j, p in enumerate(("HH", "VV")):
                        writer.writerow([mhz, name, m, p, y[j].real, y[j].imag])


if __name__ == "__main__":
    run()
