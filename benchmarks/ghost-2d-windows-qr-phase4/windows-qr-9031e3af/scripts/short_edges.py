"""Repeat only full-grid regression positions under the 32-angle public minimum.

The first P2 windows failed to reproduce a prior pass. Change both the start and
the batching while preserving a high-response incidence for normalization.
"""

from design import task
from reduce_case import plan


def trials():
    chosen = []
    for degree, thread, first_width, starts in (
        (2, 4, 32, (165, 168, 171, 175, 181, 184)),
        (2, 4, 28, (168, 170, 175, 180)),
        (3, 4, 32, (185, 187, 191, 324, 326)),
        (3, 1, 32, (183, 185, 187, 191, 324, 326)),
    ):
        mode = "s" if degree == 2 else "t"
        parent = f"coatHighP{degree}" + ("t1" if thread == 1 else "")
        for start in starts:
            name = f"edgeP{degree}t{thread}w{first_width}a{start}"
            v = task(
                name,
                "coatHigh",
                threads=thread,
                degree=degree,
                width=first_width,
                order=f"start{start}x32",
            )
            chosen.append((v, [mode + "-auto", mode + "-qr"], parent))
    return chosen


if __name__ == "__main__":
    print("short regression searches", len(plan("edges", trials())))
