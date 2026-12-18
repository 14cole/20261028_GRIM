"""Fresh current-default controls at nearby grids with field or equilibrated misses.

These six grids were selected from the four-thread P3 results before timing.
They test both changes against the shipping settings on a common set of inputs.
"""

from design import audit, save, task
from timing import schedule

GRIDS = (44, 50, 51, 54, 55, 56)
VARIANTS = [fit + "-" + mode for mode in ("off", "auto", "qr") for fit in ("s", "t", "w")]


def make():
    jobs = []
    cost = []
    for m in GRIDS:
        for n in (1, 4):
            key = f"limit{m}t{n}"
            cell = task(key, "coatHighN" + str(m), threads=n, degree=3)
            jobs.extend(audit(cell, VARIANTS))
            if n == 4:
                cost.append((key, "default", 4))
                if m in (50, 55):
                    cost.extend([(key, "wQR", 4), (key, "cost", 4)])
    save("41-boundary", jobs)
    schedule("42-boundarycost", cost)


if __name__ == "__main__":
    make()
