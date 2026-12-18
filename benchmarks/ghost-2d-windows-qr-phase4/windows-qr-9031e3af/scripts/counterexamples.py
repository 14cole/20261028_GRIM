"""Independent confirmations for unexpected P3 failures. All exploratory follow-ups."""

from campaign import cells
from design import audit, save, task
from reduce_case import plan
from timing import schedule


def make():
    save(
        "31-confirm",
        cells(
            audit(
                task(c + "P3t1", case=c, threads=1, degree=3),
                ["s-auto", "w-off", "t-off", "w-auto", "t-auto", "w-qr", "t-qr"],
            )
            for c in ("coatSkew", "coatHigh")
        ),
    )
    trials = []
    for case, p, angle in (
        ("coatSkew", 3, 205),
        ("coatHigh", 2, 194),
        ("coatHigh", 3, 271),
        ("coatHigh", 3, 11),
        ("coatHigh", 3, 214),
    ):
        for n in (4, 1) if p == 3 and angle in (205, 271) else (4,):
            variants = ["w-off", "t-off", "w-qr", "t-qr"]
            if case == "coatSkew" or p == 2:
                variants.extend(["s-off", "s-qr"])
            parent = case + f"P{p}" + ("t1" if n == 1 else "")
            spec = task(f"one{parent}d{angle}", case, threads=n, degree=p, order=f"start{angle}x1")
            trials.append((spec, variants, parent))
    print("short P3, P2", len(plan("highorder", trials)))
    # Report these exploratory cells separately from the original timing schedule.
    schedule(
        "32-issuecost",
        [
            (key, contrast, 4)
            for key in ("coatSkewP3", "coatHighP2")
            for contrast in ("default", "cost", "wQR", "fitQR", "wRhs")
        ],
    )


if __name__ == "__main__":
    make()
