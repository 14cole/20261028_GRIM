"""Short reproductions for the second budget and additional frequency failure."""

from design import task
from reduce_case import plan


def make():
    trials = []
    for k, case, p, f, n, variant, spans in (
        ("coatHigh1", "coatHigh", 1, 1.0, 1, ["s-auto", "s-qr"], [(246, 32)]),
        ("coatSkewP3t1", "coatSkew", 3, 1.0, 1, ["w-qr", "t-qr"], [(190, 32)]),
        ("field1350t1", "coatSkewHigh", 1, 1.35, 1, ["w-qr", "t-qr"], [(240, 32)]),
        ("field1340t4", "coatSkewHigh", 1, 1.34, 4, ["w-off", "w-qr", "t-qr"], [(298, 1), (282, 32)]),
        (
            "coatHighP3t1",
            "coatHigh",
            3,
            1.0,
            1,
            ["w-qr", "t-qr"],
            [(11, 1), (181, 1), (0, 32), (168, 32), (256, 32)],
        ),
        ("coatHighP3t1", "coatHigh", 3, 1.0, 1, ["t-auto", "t-qr"], [(198, 32), (329, 32)]),
        ("coatHighP3", "coatHigh", 3, 1.0, 4, ["t-auto", "t-qr"], [(315, 32), (320, 32), (183, 32)]),
    ):
        for start, count in spans:
            label = f"rep{k}n{start}x{count}"
            cell = task(
                label,
                case,
                degree=p,
                freq=f,
                threads=n,
                width=32 if count == 32 else 256,
                order=f"start{start}x{count}",
            )
            trials.append((cell, variant, k))
    print("additional short runs", len(plan("repeat", trials)))


if __name__ == "__main__":
    make()
