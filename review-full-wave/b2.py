from refs import *
from report import save, plot
from b1 import cond


def main():
    res = {}
    r = 0.44
    with open("data/B2_condition.csv", "w") as out:
        print("m,real_ohms,imag_ohms,estimated_condition_1", file=out)
        for m in (2, 3, 4, 5, 6):
            g = Mesh(sphere(r, m)).operators().incident(az)
            print(m, g.n, g.L.max())
            zs = [z * x for z in [5, 50, 200, 375, 1000, 2000] for x in [1, 1j, -1j]]
            zs.extend(1j * eta * 0.5 + x for x in (0, 0.01, 0.1, 1, 5, 20))
            for z in zs:
                if m in (3, 5) and z not in zs[-6:]:
                    continue
                ref = db(mie(r, z / eta) * wave**2)
                u = abs(db(mie(r, z / eta, 52) * wave**2) - ref)
                A, B = g.system(z / eta)
                print(m, z.real, z.imag, cond(A), sep=",", file=out, flush=True)
                y = db(g.field(solve(A, B), z / eta) * wave**2)
                res["sphere" + str(m), freq, str(z)] = y, ref, u
    save("B2sphere", res)
    plot(
        "B2sphere",
        res,
        [
            ("sphere6", freq, 0, [str(0.5j * eta)]),
            ("sphere6", freq, 0, [str(0.5j * eta + 1)]),
            ("sphere6", freq, 0, ["375"]),
        ],
    )


def round_cases(part, names):
    res = {}
    for name in names:
        th, z = cases[name]
        ref, u = refs(name)
        for h in [0.19, 0.12, 0.085]:
            t, Z = disk(h, th, z)
            g = Mesh(t).operators().incident(az)
            print(name, h, g.n, g.L.max(), flush=True)
            res[name, freq, str(h)] = db(g.solve(Z) * wave**2), ref, u
    save(part, res)
    for i in range(0, len(names), 3):
        plot(
            part + str(i),
            res,
            [(name, freq, 0, ["0.19", "0.12", "0.085"]) for name in names[i : i + 3]],
        )


if __name__ == "__main__":
    if len(sys.argv) == 1:
        main()
    elif sys.argv[1] == "B2":
        round_cases("B2", ["all", "half", "two", "react", "opposite", "hi", "lo"])
    elif sys.argv[1] == "B3":
        round_cases("B3", ["one", "both"])
