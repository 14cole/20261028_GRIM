"""Retest the nested standard VV crossing with a local peak closer to the full peak."""

from design import audit, case, save, SEED

if __name__ == "__main__":
    jobs = []
    for t in (4, 1):
        for lo, n, width in ((88, 32, 32), (200, 60, 32), (200, 64, 32), (0, 256, 256)):
            spec = case(
                f"vv{lo}n{n}t{t}",
                "n5_100",
                t,
                start=lo,
                count=n,
                width=width,
                seed=SEED,
            )
            jobs.extend(audit(spec, "s"))
    save("24-nested", jobs)
