"""Search only with intact public calls. Confirm every short sweep with fresh LU."""

from design import task
from reduce_case import plan


def windows():
    found = []
    # Include a peak of the original HH dense pattern in each short field test.
    # Each window also includes a field angle newly failing with standard support.
    for case, parent, starts, peak, angle in (
        ("coatHigh", "coatHigh4", (246, 251, 256, 260, 265, 270), 270, 277),
        ("coatSkewHigh", "coatSkewHight4", (138, 140, 143, 145, 147, 149), 169, 149),
        ("coatMixed", "coatMixedt4", (128, 131, 135, 138, 141, 144), 144, 159),
    ):
        for i in starts:
            assert i <= angle < i + 32 and i <= peak < i + 32
            found.append(
                (
                    task(f"{case}Short{i}", case, order=f"start{i}x32", width=32),
                    ["s-auto", "s-qr"],
                    parent,
                )
            )
    return found


def references():
    found = []
    for case, parent, angle in (
        ("coatOffset", "coatOffsett4", 346),
        ("coatSkewHigh", "coatSkewHight4", 149),
        ("coatMixed", "coatMixedt4", 159),
    ):
        found.append(
            (
                task(f"{case}One", case, order=f"start{angle}x1"),
                ["s-off", "s-qr", "w-qr", "t-qr"],
                parent,
            )
        )
    for case, parent, case_len in (
        ("coatSkewHigh", "coatSkewHight4", 256),
        ("coatMixed", "coatMixedt4", 256),
        ("coatHigh", "coatHigh4", 278),
        ("coatHigh", "coatHigh4", 303),
    ):
        found.append(
            (
                task(f"{case}Until{case_len}", case, order=f"prefix{case_len}"),
                ["s-auto", "s-qr", "s-off"],
                parent,
            )
        )
    for a, n in ((329, 32), (256, 105)):
        found.append(
            (
                task(f"coatOffsetEnd{n}", "coatOffset", order=f"start{a}x{n}", width=n),
                ["t-auto", "t-qr", "w-auto", "w-qr"],
                "coatOffsett4",
            )
        )
    return found


if __name__ == "__main__":
    print(len(plan("windows", windows())), len(plan("material", references())))
