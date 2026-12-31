from A2 import *

res = {}
cut = {}
for name in ["canards", "straight"]:
    b, r = [run(name, h) for h in [0.24, 0.2]]
    for label, h, local in [
        ("base", 0.3, 1),
        ("foot", 0.3, 0.35),
        ("uniform", 0.26 if name == "canards" else 0.29, 1),
    ]:
        y = run(name, h, local)
        u = abs(b - r)
        res[name, 1.5, label] = y, r, u
        cut[name, 1.5, label] = y[362:724], r[362:724], u[362:724]
save("roots", res, az, el)
plot(
    "roots",
    cut,
    [(name, 1.5, 0, ["base", "foot", "uniform"]) for name in ["canards", "straight"]],
)
