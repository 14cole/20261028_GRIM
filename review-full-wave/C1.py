from b1 import *

res = {}
with open("data/C1_summary.csv", "w") as f:
    print("case,label,N,max_side,miss_of_362,weak_miss,weak_total", file=f)
    for name in ["thin", "thick", "duct"]:
        th, z = cases[name]
        r, u = refs(name)
        weak = r < r.max() - 20
        for h in [0.235, 0.19, 0.15, 0.12, 0.09]:
            for edge in [False, True]:
                t, _ = disk(h, th, z, name == "duct", edge)
                g = Mesh(t).operators().incident(az)
                y = db(g.solve(alpha=0.05) * wave**2)
                label = ("rim" if edge else "base") + str(h)
                res[name, freq, label] = y, r, u
                m = abs(y - r) > 3
                print(
                    name,
                    label,
                    g.n,
                    g.L.max(),
                    m.sum(),
                    (weak & m).sum(),
                    weak.sum(),
                    sep=",",
                    file=f,
                    flush=True,
                )
save("C1", res)
plot(
    "C1",
    res,
    [
        (name, freq, p, ["base0.235", "rim0.235", "base0.12"])
        for name, p in [("thin", 1), ("thick", 0), ("duct", 0)]
    ],
)
