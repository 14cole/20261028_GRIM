"""Smallest public request that can try angular QR, plus retained-prefix controls."""

from design import task
from reduce_case import plan


def selected():
    cases = []
    for key, case, p, f, starts, variants in (
        ("coatSkewP3", "coatSkew", 3, 1, (190,), ["w-auto", "w-qr", "t-qr"]),
        ("coatHighP3", "coatHigh", 3, 1, (0, 168, 198, 256, 329), ["t-auto", "t-qr", "w-qr"]),
        ("coatHighP2", "coatHigh", 2, 1, (164, 176, 180), ["s-auto", "s-qr"]),
        ("coatSkewHighf1350", "coatSkewHigh", 1, 1.35, (240,), ["w-auto", "w-qr", "t-qr"]),
    ):
        for i in starts:
            cell = task(f"active{key}n{i}", case, degree=p, freq=f, width=32, order=f"start{i}x32")
            cases.append((cell, variants, key))
    for p, k, mode in ((2, 256, "s"), (3, 256, "t"), (3, 347, "t")):
        parent = f"coatHighP{p}"
        cell = task(f"active{parent}until{k}", "coatHigh", degree=p, order=f"prefix{k}")
        cases.append((cell, [mode + "-auto", mode + "-qr"], parent))
    for angle in (180, 345):
        cell = task(f"oneTightHigh{angle}", "coatHigh", degree=3, order=f"start{angle}x1")
        cases.append((cell, ["t-off", "t-qr", "w-qr"], "coatHighP3"))
    return cases


if __name__ == "__main__":
    print("active short jobs", len(plan("active", selected())))
