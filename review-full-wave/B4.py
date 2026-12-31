"""Check the PEC limit at an impedance step with a conforming RWG mesh."""

from b1 import *

results = {}
for h in [0.19, 0.12, 0.085]:
    r, u = refs("half")
    t, z = disk(h, *cases["half"])
    g = Mesh(t).operators().incident(az)
    for q in [0, 1, 0.01, 0.0001]:
        Z = np.where(z == 0, q / eta, z)
        y = db(g.solve(Z) * wave**2)
        if q == 0:
            base = y
        print(h, q, "max change from termination", max(abs(y - base)))
        results["half" + str(h), freq, str(q)] = y, r, u
save("B4", results)
plot(
    "B4",
    results,
    [("half" + str(h), freq, 0, ["0", "1", "0.01"]) for h in [0.19, 0.12, 0.085]],
)
