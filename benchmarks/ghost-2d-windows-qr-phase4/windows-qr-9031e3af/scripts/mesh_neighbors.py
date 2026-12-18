"""Check the non-monotonic P1 miss near 640 subdivisions per side."""

from design import audit, save, task

if __name__ == "__main__":
    trials = []
    for n, t in ((639, 4), (641, 4), (640, 1), (620, 4), (660, 4)):
        case = task(f"near{n}t{t}", f"coatN{n}", threads=t)
        trials.extend(audit(case, ["w-off", "w-qr", "t-qr"]))
    save("36-neighbors", trials)
