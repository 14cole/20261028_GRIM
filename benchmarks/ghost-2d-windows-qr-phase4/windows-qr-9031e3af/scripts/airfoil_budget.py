"""Complete the fresh-process four-way factorial matrix at each airfoil frequency."""

from config import read
from design import PLANS, audit, save, task
from reduce_case import plan as short_plan
from reference_links import declaration
from timing import schedule


def design():
    variants = ["s-auto", "s-qr", "w-auto", "w-qr"]
    cases = []
    for i in (6, 5, 7, 1, 2, 3, 4, 8, 10):
        a = task(
            f"air{i}t1",
            f"air{i}",
            1,
            i,
            storage="mapped" if i >= 7 else "split" if i >= 5 else "memory",
        )
        cases.extend(audit(a, variants))
    cases = [j for j in cases if j["profile"] != "lu" or j["key"] not in declaration()]
    save("43-airbudget", cases)
    short_plan(
        "footprint",
        [
            (
                task(f"one6t{n}", "air6", n, 6, storage="split", order="start0x1"),
                ["s-qr", "w-qr"],
                f"air6t{n}",
            )
            for n in (1, 4)
        ],
    )
    covered = {
        (j["key"], j["contrast"])
        for n in ("25-nine", "26-high", "27-low")
        for j in read(PLANS / (n + ".json"))
    }
    for t, name in ((1, "44-airtime"), (4, "45-airfits")):
        request = [
            (f"air{i}t{t}", comparison)
            for i in range(1, 11)
            for comparison in ("default", "sQR", "wQR", "fitQR")
        ]
        schedule(name, [(k, c, 4) for k, c in request if (k, c) not in covered])
        combined = [
            j
            for n in ("25-nine", "26-high", "27-low", name)
            for j in read(PLANS / (n + ".json"))
            if j["threads"] == t
        ]
        for k, c in request:
            assert len([j for j in combined if j["key"] == k and j["contrast"] == c]) == 8


if __name__ == "__main__":
    design()
