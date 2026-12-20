"""Reduce the new standard-fit nested VV crossovers without changing the geometry or the tolerances."""

from design import audit, case, save, SEED


def plan():
    for t in (1, 4):
        items = []
        for start, count in [
            (120, 1),
            (218, 1),
            (96, 32),
            (200, 32),
            (0, 128),
            (128, 128),
        ]:
            j = case(
                f"vv{start}n{count}t{t}",
                "n5_100",
                t,
                start=start,
                count=count,
                seed=SEED,
                width=256 if count == 1 else count,
            )
            items.extend(audit(j, "s"))
        save(f"18-vv{t}", items)


if __name__ == "__main__":
    plan()
