import csv
from report import *


def load(file, name, label):
    with open("data/" + file + ".csv") as f:
        a = [r for r in csv.DictReader(f) if r["body"] == name and r["run"] == label]
    return tuple(
        np.array([float(r[k]) for r in a])
        for k in ["test_dBsm", "ref_dBsm", "ref_change_dB"]
    )


res = {}
for file, body, la, lb in [
    ("C1", "thin", "base0.235", "base0.19"),
    ("C1", "thick", "base0.235", "base0.19"),
    ("C1", "thin", "base0.19", "rim0.19"),
    ("B2", "react", "0.19", "0.12"),
]:
    a, r, u = load(file, body, la)
    b, _, _ = load(file, body, lb)
    settled = (abs(a - b) <= 2) & (u <= 0.5)
    both = settled & (abs(a - r) > 3) & (abs(b - r) > 3)
    i = np.argmax(np.where(both, abs(b - r), -1))
    print(
        body,
        la,
        lb,
        settled.sum(),
        both.sum(),
        sum(both & (r < r.max() - 20)),
        i // 2,
        ["HH", "VV"][i % 2],
        a[i],
        b[i],
        r[i],
        a[i] - r[i],
        b[i] - r[i],
        r.max() - r[i],
        u[i],
    )
    for lab, y in [(la, a), (lb, b)]:
        res[body, 1.5, lab] = y, r, u
plot(
    "C3",
    res,
    [
        ("thin", 1.5, 1, ["base0.235", "base0.19", "rim0.19"]),
        ("thick", 1.5, 0, ["base0.235", "base0.19"]),
        ("react", 1.5, 0, ["0.19", "0.12"]),
    ],
)
