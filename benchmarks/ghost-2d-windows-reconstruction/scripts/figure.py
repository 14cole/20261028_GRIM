"""Draw the 9 GHz HH failure mechanisms using only rechecked, scalar evidence."""

import csv
import math
import sys
from html import escape
from pathlib import Path


def prepare(dest):
    from common import OUT, load
    from fields import table

    rows = []
    for name, first in [("diag-control", 0), ("diag-refine", 256)]:

        def batch(run):
            return next(
                d
                for p in (OUT / run).glob("diagnosis-*.json")
                if (d := load(p))["position"] == 9 and d["batch"] % 4 >= 2 and d["start"] == first
            )

        b = batch(name)
        c = batch("diag-compact")
        r = batch("diag-refine")
        with (dest / "corrections.csv").open() as fp:
            fixes = {
                int(float(row["angle"])): float(row["checked"])
                for row in csv.DictReader(fp)
                if row["run"] == "diag-refine" and float(row["GHz"]) == 9 and row["pol"] == "HH"
            }
        for origin, support, raw in zip(b["columns"], c["columns"], r["columns"], strict=True):
            assert origin["angle"] == support["angle"] == raw["angle"]
            idx = int(origin["angle"])
            rows.append(
                dict(
                    angle=idx,
                    checked=origin["checked"],
                    excitation=origin["exc_dim"],
                    propagated=origin["basis_dim"],
                    corrected=fixes.get(idx),
                    compact=support["checked"],
                )
            )
    assert [r["angle"] for r in rows] == list(range(361))
    table(dest / "figure-data.csv", rows)


def draw(dest):
    with (dest / "figure-data.csv").open() as fp:
        rows = [{k: float(v) if v else None for k, v in r.items()} for r in csv.DictReader(fp)]
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="533" viewBox="0 0 1120 533" role="img" aria-labelledby="title desc">',
        '<title id="title">9 GHz HH reconstruction before recovery</title>',
        '<desc id="desc">In the first batch the excitation error follows the rejected columns. In the second, exposed after repair, propagated basis error dominates instead. Restricting QR to active rows passes both.</desc>',
        '<rect width="1120" height="533" fill="#fcfcfa"/>',
        '<g font-family="Segoe UI,Arial,sans-serif" fill="#10283a">',
    ]

    def label(x, y, s, size=14, weight=400, fill="#10283a", align="start"):
        out.append(
            f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-size="{size}" font-weight="{weight}" text-anchor="{align}">{escape(s)}</text>'
        )

    def line(x, y, xx, yy, color, width=1, dash="none"):
        out.append(
            f'<path d="M{x:.1f} {y:.1f}L{xx:.1f} {yy:.1f}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>'
        )

    label(32, 36, "What failed at 9 GHz in HH?", 25, 700)
    label(
        32,
        62,
        "Backward error per azimuth on the stock mesh   /   log scale   /   original accept limit 1e−12",
        16,
        fill="#435969",
    )
    colors = {
        "checked": "#16344e",
        "excitation": "#c2550e",
        "propagated": "#8352a4",
        "compact": "#007c70",
    }
    for x, k, title in [
        (35, "checked", "Checked before repair"),
        (265, "excitation", "Excitation term"),
        (456, "propagated", "Basis error term"),
        (649, "compact", "Exact-support QR"),
    ]:
        line(x, 93, x + 24, 93, colors[k], 3)
        label(x + 32, 98, title, 15)
    out.append('<circle cx="855" cy="93" r="4" fill="#126acf"/>')
    label(869, 98, "Rechecked after repair", 15)
    for left, subset, head, sub, ticks in [
        (
            83,
            rows[:256],
            "First batch  /  0°–255°",
            "Stock PR #63",
            [0, 45, 90, 135, 180, 225, 255],
        ),
        (
            628,
            rows[256:],
            "Second batch  /  256°–360°",
            "After first-batch repair",
            [256, 275, 295, 315, 335, 360],
        ),
    ]:
        w = 455

        def X(i):
            return left + (i - subset[0]["angle"]) * w / (len(subset) - 1)

        def Y(value):
            return 181 + (min(18, max(8, -math.log10(max(value, 1e-300)))) - 8) * 26.0

        label(left, 133, head, 18, 650)
        count = sum(row["checked"] > 1e-12 for row in subset)
        label(left, 155, f"{sub}  ·  {count} failures", 15, fill="#435969")
        for k in [8, 10, 12, 14, 16, 18]:
            y = Y(10.0**-k)
            line(left, y, left + w, y, "#d3dce0")
            label(left - 9, y + 5, f"1e−{k}", 13, align="end")
        for i in ticks:
            line(X(i), 181, X(i), 441, "#e2e9ec")
            label(X(i), 463, f"{i}°", 13, align="middle")
        for k in ["checked", "excitation", "propagated", "compact"]:
            points = " ".join(f"{X(row['angle']):.1f},{Y(row[k]):.1f}" for row in subset)
            width = 3.5 if k == "checked" else 1.5
            out.append(
                f'<polyline points="{points}" fill="none" stroke="{colors[k]}" stroke-width="{width}" stroke-linejoin="round"/>'
            )
        line(left, Y(1e-12), left + w, Y(1e-12), "#a52c26", 2, "7 4")
        for r in subset:
            if r["corrected"] is not None:
                out.append(
                    f'<circle cx="{X(r["angle"]):.1f}" cy="{Y(r["corrected"]):.1f}" r="2.6" fill="#126acf" stroke="white" stroke-width=".6"/>'
                )
    label(
        32,
        495,
        "The dashed line is the acceptance limit. The two panels have different angular spans. Values below 1e−18 are clipped.",
        14,
        fill="#435969",
    )
    label(
        32,
        518,
        "Stock retries the full first batch and skips the second reconstruction. The right panel shows the newly exposed trial.",
        14,
        fill="#435969",
    )
    out.append("</g></svg>")
    (dest / "hh-9ghz.svg").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    if "--prepare" in sys.argv:
        prepare(dest)
    draw(dest)
