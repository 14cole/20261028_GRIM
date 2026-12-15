"""A fresh-process timing plot, reproducible directly from runs.csv and pairs.csv."""

import math
import statistics
import sys
from html import escape
from pathlib import Path

from aggregate import read

NAMES = {
    "compact": "Exact-support QR",
    "orthogonal": "QR + reorthogonalization",
    "refine": "One correction",
    "twice-refine": "Up to two corrections",
    "discard": "Correct, then clear basis",
    "balance": "Operator row weights",
    "unit": "Unit row weights",
    "direct": "Compression off",
    "screen": "RHS-only screen",
    "precheck": "Late screen",
    "probe": "One-column probe",
}


def blocks(root):
    runs = {r["run"]: r for r in read(root, "runs")}
    cases = {}
    for p in read(root, "pairs"):
        if p["case"] != "process":
            continue
        label = runs[p["control"]]["case"]
        if "," not in label:
            continue
        length = len(label.split(","))
        assert length in (3, 10)
        phase = p["group"]
        repeat = phase in ("rescreen", "validation")
        cases.setdefault((length, p["mode"], repeat), []).append(p)
    for n in (10, 3):
        for mode, label in NAMES.items():
            for repeat in (False, True):
                group = cases.pop((n, mode, repeat), [])
                if not group:
                    continue
                data = [float(p["delta_s"]) for p in group]
                angular = statistics.mean(float(p["angular_delta_s"]) for p in group)
                yield n, label + (" · later" if repeat else ""), data, angular
    assert not cases


def draw(root):
    values = list(blocks(root))
    moves = [v for n, label, points, angular in values for v in points + [angular]]
    low = 10 * math.floor((min(moves + [0]) - 1) / 10)
    high = 10 * math.ceil((max(moves + [0]) + 1) / 10)
    width = 1190
    height = 196 + len(values) * 35
    left, right = 352, 918
    navy, muted, blue, teal, grid = "#102d43", "#445f73", "#135aa0", "#00796c", "#d5e1e8"

    def x(v):
        return left + (v - low) / (high - low) * (right - left)

    art = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">',
        '<title id="title">Change in wall time and angular work versus PR 63</title>',
        '<desc id="description">Fresh pairs are shown separately. Values below zero indicate a faster method. Later pairs are shown separately from primary and sensitivity measurements.</desc>',
        f'<rect width="{width}" height="{height}" fill="#fff"/>',
        '<g font-family="Segoe UI, Arial, sans-serif">',
    ]

    def label(a, b, s, size=16, color=navy, weight=400, anchor="start"):
        art.append(
            f'<text x="{a:g}" y="{b:g}" fill="{color}" font-size="{size:g}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>'
        )

    def line(a, b, c, d, color, wide=1):
        art.append(
            f'<line x1="{a:.2f}" y1="{b:g}" x2="{c:.2f}" y2="{d:g}" stroke="{color}" stroke-width="{wide}"/>'
        )

    def dot(a, b):
        art.append(
            f'<circle cx="{a:.2f}" cy="{b:g}" r="4.2" stroke="{blue}" stroke-width="2.1" fill="white"/>'
        )

    def diamond(a, b):
        art.append(
            f'<path d="M{a:.2f},{b - 6:g}l6,6 -6,6 -6,-6 Z" fill="{teal}" stroke="white" stroke-width="0.8"/>'
        )

    def signed(v):
        return (f"{v:+.2f}" if abs(v) >= 0.005 else "0.00").replace("-", "−")

    label(22, 37, "Airfoil timing changes relative to unchanged PR #63", 26, navy, 650)
    label(22, 65, "Seconds per fresh process. Negative values are faster.", 16, muted)
    dot(735, 32)
    label(751, 38, "Wall time per pair", 16, blue, 600)
    diamond(938, 32)
    label(954, 38, "Mean angular time", 16, teal, 600)
    label(1164, 65, "Numbers at right are mean changes.", 15, muted, 400, "end")
    y = 88
    for count, title in [(10, "1–10 GHz"), (3, "8–10 GHz")]:
        subset = [r for r in values if r[0] == count]
        art.append(f'<rect x="12" y="{y}" width="{width - 24}" height="34" rx="4" fill="#eaf1f6"/>')
        label(22, y + 23, title, 17, navy, 650)
        label(294, y + 23, "Pairs", 14, muted, 600, "middle")
        label(1034, y + 23, "Wall (s)", 15, blue, 600, "end")
        label(1162, y + 23, "Angular (s)", 15, teal, 600, "end")
        bottom = y + 34 + len(subset) * 35
        for i in range(low, high + 1, 10):
            label(x(i), y + 23, f"{i:+}" if i else "0", 14, muted, 600, "middle")
            line(x(i), y + 34, x(i), bottom, muted if i == 0 else grid, 1.7 if i == 0 else 1)
        y += 34
        for _, method, points, angular in subset:
            label(22, y + 22, method, 16)
            label(294, y + 22, len(points), 15, muted, 400, "middle")
            line(x(min(points)), y + 13, x(max(points)), y + 13, "#83a9c8", 2)
            for p in points:
                dot(x(p), y + 13)
            diamond(x(angular), y + 24)
            label(1034, y + 22, signed(statistics.mean(points)), 16, blue, 600, "end")
            label(1162, y + 22, signed(angular), 16, teal, 600, "end")
            line(20, y + 35, width - 20, y + 35, "#e5edf2")
            y += 35
        y += 12
    art.extend(["</g>", "</svg>"])
    (root / "paired.svg").write_text("\n".join(art) + "\n", encoding="utf-8")


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
