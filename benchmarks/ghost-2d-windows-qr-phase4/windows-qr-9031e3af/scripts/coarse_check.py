"""Repeat the five weighted field-limit crossings and fill the gaps below that mesh."""

from design import audit, save, task
from ladder import COUNTS, cell


def generate():
    jobs = []
    variants = ["w-off", "w-auto", "w-idle", "w-qr", "t-off", "t-auto", "t-qr"]
    for t in (1, 4):
        entry = task(f"again56t{t}", "coatHighN56", threads=t, degree=3)
        jobs.extend(audit(entry, variants))
    for n in range(25, 56):
        if n not in COUNTS:
            jobs.extend(cell("High", n, ["w-off", "w-auto", "w-qr", "t-qr"]))
    save("39-fine", jobs)


if __name__ == "__main__":
    generate()
