"""Repeat identical source settings after the F053 field digest changed without a mask change."""

from design import case, audit, save, SEED


if __name__ == "__main__":
    jobs = []
    for threads, orders in (
        (4, ("RQB", "QBR", "RBQ")),
        (1, ("BQR", "RQB", "QBR", "RBQ")),
    ):
        for i, order in enumerate(orders, 1 + (threads == 4)):
            spec = case(
                f"rep53t{threads}r{i}", "coatHighN96", threads, degree=3, seed=SEED
            )
            jobs += audit(spec, "w", arms=order)
    save("20-repeat", jobs)
