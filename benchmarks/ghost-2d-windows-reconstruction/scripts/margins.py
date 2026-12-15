"""Plot independent dense residual and field ratios using only the published CSV."""

import math
import sys
from html import escape
from pathlib import Path

from aggregate import read

CASES = [
    ("Stock airfoil", [(f"air{i}", f"{i} GHz") for i in range(1, 11)]),
    (
        "Other meshes and materials",
        [
            ("foil2", "Cambered foil"),
            ("trap2", "Magnetic dielectric"),
            ("coat", "Coated PEC"),
            ("bridge60", "60 µm bridge"),
            ("tilted60", "Rotated bridge"),
            ("sheet40", "P3 mixed sheet"),
            ("slabs4", "Four slabs"),
            ("rotated80", "80 µm gap"),
            ("blob3", "Asymmetric PEC"),
            ("bodies600", "600 µm bodies"),
            ("bodies100mm", "100 mm bodies"),
            ("bridge600", "600 µm bridge"),
        ],
    ),
    (
        "9 GHz stress cases",
        [
            ("curved9", "Cambered foil"),
            ("air9w128", "128-column cap"),
            ("air9w192", "192-column cap"),
        ],
    ),
]


def draw(dest):
    data = {(r["case"], r["mode"]): r for r in read(dest, "dense_summary")}
    assert {c for c, _ in data} <= {case for _, items in CASES for case, _ in items}
    sections = [
        (
            name,
            [(c, label) for c, label in items if (c, "stock") in data and (c, "compact") in data],
        )
        for name, items in CASES
    ]
    sections = [s for s in sections if s[1]]
    rows = []
    top = 178
    y = top
    for title, items in sections:
        rows.append((y, title, None))
        y += 30
        for c, label in items:
            rows.append((y, label, c))
            y += 27
        y += 6
    bottom = y - 16
    height = bottom + 65
    ink = "#10283a"
    gray = "#536b7e"
    teal = "#007c70"
    warn = "#b33221"
    art = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="{height}" viewBox="0 0 1120 {height}" role="img" aria-labelledby="title desc">',
        '<title id="title">Independent same-mesh comparisons on Windows</title>',
        '<desc id="desc">Each row shows the larger residual and the larger field discrepancy as fractions of their respective limits. Values above one fail. See dense_summary.csv for all individual numbers.</desc>',
        '<rect width="100%" height="100%" fill="#fcfcfb"/>',
        '<g font-family="Segoe UI,Arial,sans-serif">',
    ]

    def text(x, y, s, size=15, fill=ink, weight=400, align="start"):
        art.append(
            f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{align}">{escape(s)}</text>'
        )

    def marker(x, y, method):
        if method == 0:
            art.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5.5" fill="white" stroke="{ink}" stroke-width="1.7"/>'
            )
        else:
            art.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.6" fill="{teal}" stroke="white" stroke-width=".5"/>'
            )

    text(30, 36, "Independent checks against dense LU", 25, ink, 700)
    text(
        30,
        63,
        "Worst discrepancy divided by its acceptance limit. A result above 1 fails that check.",
        16,
        gray,
    )
    marker(38, 91, 0)
    text(53, 96, "PR #63")
    marker(154, 91, 1)
    text(169, 96, "Exact-support QR")
    text(1055, 96, "Values at right follow the same order", 14, gray, 400, "end")
    columns = [
        (211, ("physical", "equilibrated"), 1e-12, "Physical or equilibrated residual"),
        (676, ("VV", "HH"), 1e-10, "VV or HH complex field"),
    ]

    def ratio(case, method, keys, limit):
        r = data[case, method]
        return max(float(r[k]) for k in keys) / limit

    def fmt(v):
        return f"{v:.3g}"

    values = [
        ratio(case, m, keys, limit)
        for _, _, case in rows
        if case
        for m in ("stock", "compact")
        for _, keys, limit, _ in columns
    ]
    assert min(values) > 0
    lo = min(-3, math.floor(math.log10(min(values))))
    hi = max(1, math.ceil(math.log10(max(values))))
    width = 291

    def offset(v):
        return width * (math.log10(v) - lo) / (hi - lo)

    for x, keys, limit, header in columns:
        text(x, 129, header, 17, ink, 650)
        start = x + offset(1)
        art.append(
            f'<rect x="{start}" y="{top - 12}" width="{x + width - start}" height="{bottom - top + 14}" fill="#fcece5"/>'
        )
        for k in range(lo, hi + 1):
            xx = x + offset(10**k)
            stroke = warn if k == 0 else "#d0dce3"
            text(
                xx,
                154,
                f"{10**k:.4g}",
                13,
                warn if k == 0 else gray,
                600 if k == 0 else 400,
                "middle",
            )
            art.append(
                f'<path d="M{xx:.2f} {top - 12}V{bottom + 2}" stroke="{stroke}" stroke-width="{1.5 if k == 0 else 1}"/>'
            )
    for cy, label, case in rows:
        if case is None:
            art.append(f'<rect x="24" y="{cy - 11}" width="1072" height="24" fill="#e7eef2"/>')
            text(34, cy + 6, label, 15, ink, 650)
            continue
        text(34, cy + 5, label)
        for x, keys, limit, _ in columns:
            a, b = [ratio(case, m, keys, limit) for m in ("stock", "compact")]
            xx, zz = x + offset(a), x + offset(b)
            art.append(f'<path d="M{xx:.1f} {cy}H{zz:.1f}" stroke="#8ca9b5" stroke-width="1.8"/>')
            marker(xx, cy, 0)
            marker(zz, cy, 1)
            problem = max(a, b) > 1
            text(
                x + width + 21,
                cy + 5,
                fmt(a) + " / " + fmt(b),
                13,
                warn if problem else gray,
                650 if problem else 400,
            )
    text(
        30,
        height - 22,
        "Log scales. Limits are 1e−12 for both residuals and 1e−10 for each peak-normalized complex field. Values are rounded.",
        14,
        gray,
    )
    art.append("</g></svg>")
    (dest / "dense-margins.svg").write_text("\n".join(art) + "\n", encoding="utf-8")


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
