"""Two nominally settled references checked against a separate analytic series."""

from report import *


def read(m):
    with open("data/B2sphere.csv") as f:
        rows = [
            a
            for a in csv.DictReader(f)
            if a["run"] == "200j" and a["body"] == f"sphere{m}"
        ]
    return tuple(
        np.array([float(a[k]) for a in rows])
        for k in ("test_dBsm", "ref_dBsm", "ref_change_dB")
    )


a, r, u = read(4)
b, _, _ = read(6)
s = abs(a - b) <= 0.5
both = s & (abs(a - r) > 3) & (abs(b - r) > 3)
print(s.sum(), both.sum(), sum(abs(a - r) > 3), sum(abs(b - r) > 3))
for i in np.where(both)[0]:
    print(i // 2, ["HH", "VV"][i % 2], a[i], b[i], r[i], a[i] - r[i], b[i] - r[i], u[i])
res = {
    ("sphere", 1.5, "480 edges"): (a, r, u),
    ("sphere", 1.5, "1080 edges"): (b, r, u),
}
plot("A3", res, [("sphere", 1.5, p, ["480 edges", "1080 edges"]) for p in [0, 1]])
