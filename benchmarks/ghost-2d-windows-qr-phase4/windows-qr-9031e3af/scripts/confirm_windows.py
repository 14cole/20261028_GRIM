"""Leave the first 52 observed directions untouched. Run prospective tests of
the best predicted windows and deliberately marginal P2/P3 intervals.
"""

from design import task
from reduce_case import plan


def trials():
    choices = [
        (2, 4, 172, 29),
        (2, 4, 173, 31),  # Lower estimated ordinary F at 194 and 195.
        (2, 4, 193, 31),
        (2, 4, 181, 27),  # Near-limit controls, opposite directions.
        (3, 4, 190, 27),
        (3, 1, 190, 27),  # 214 degrees, both budgets.
        (3, 4, 326, 29),
        (3, 1, 326, 29),  # 345 and 346, both budgets.
        (3, 4, 185, 31),
        (3, 1, 320, 27),  # Deliberately marginal first-batch controls.
    ]
    out = []
    for order, n, start, width in choices:
        parent = f"coatHighP{order}" + ("t1" if n == 1 else "")
        stem = f"prospectiveP{order}t{n}w{width}a{start}"
        case = task(stem, "coatHigh", threads=n, degree=order, width=width, order=f"start{start}x32")
        fit = "s" if order == 2 else "t"
        out.append((case, [fit + "-auto", fit + "-qr"], parent))
    return out


if __name__ == "__main__":
    print("Prospective jobs", len(plan("prospective", trials())))
