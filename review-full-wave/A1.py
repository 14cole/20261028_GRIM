"""Budget scenarios anchored to issue 81 comment 8244360225. No new timings."""

from math import sqrt
import csv

# Single precision four thread results on 1448 co-pol levels at the anchor frequency.
anchors = [
    ("canards", 5, 32880, 280, 9.9, 14781, 205, 7.2),
    ("straight", 3, 18108, 66, 3.6, 8286, 82, 2.9),
    ("mid", 3, 19122, 76, 3.9, 12123, 95, 3.9),
]
with open("data/A1.csv", "w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        "body method anchor_GHz GHz N one_matrix_GiB scaled_peak_GiB minutes_N2 minutes_N3".split()
    )
    for body, base, *runs in anchors:
        for label, (n, t, m) in zip(["whole", "joined"], (runs[:3], runs[3:])):
            for fr in [3, 5, 6, 7, 10]:
                s = (fr / base) ** 2
                size = round(n * s)
                row = [
                    body,
                    label,
                    base,
                    fr,
                    size,
                    8 * size**2 / 2**30,
                    m * s * s,
                    t * s * s / 60,
                    t * s**3 / 60,
                ]
                w.writerow(row)
                if fr == 5:
                    print(*row)
            print(
                body,
                label,
                "GHz ceilings from scaled peak",
                *(base * (budget / m) ** 0.25 for budget in (24, 52)),
            )
for budget in [24, 52]:
    n = int(sqrt(budget * 2**30 / 8))
    print(budget, "GiB, maximum unknowns", n, "fully coated edges", n // 2)
looks = [804, 1361, 1169, 1114, 1171, 1218, 1021, 1063]
print("denominator", sum(looks), 1448 * len(looks), sum(looks) / (1448 * len(looks)))
