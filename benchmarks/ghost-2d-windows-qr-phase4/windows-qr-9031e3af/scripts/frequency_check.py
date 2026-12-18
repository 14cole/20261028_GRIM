"""Confirm a weighted P1 field miss at another budget and check local frequency sensitivity."""

from campaign import cells
from design import STOCK, audit, save, task
from reduce_case import plan

CASE = "coatSkewHigh"


def make():
    trials = []
    for mhz in (1250, 1300, 1340, 1349, 1350, 1351, 1360, 1400, 1450):
        budget = 1 if mhz == 1350 else 4
        fits = [*STOCK, "s-qr", "t-qr", "w-qr"] if mhz == 1350 else ["w-off", "w-qr", "t-qr"]
        trials.append(audit(task(f"field{mhz}t{budget}", CASE, threads=budget, freq=mhz / 1000), fits))
    save("34-field", cells(trials))
    cases = []
    for n in (4, 1):
        key = f"field1350t{n}" if n == 1 else "coatSkewHighf1350"
        for order, width in (("start255x1", 256), ("start139x117", 117)):
            cases.append(
                (
                    task(f"check{n}f1350{width}", CASE, threads=n, freq=1.35, width=width, order=order),
                    ["w-off", "w-auto", "w-qr", "t-off", "t-qr"],
                    key,
                )
            )
    print("short field", len(plan("field", cases)))


if __name__ == "__main__":
    make()
