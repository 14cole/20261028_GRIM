"""Plot the retained B2 sample window and the contemporaneous, allowlisted Windows events."""

import csv
import sys
from datetime import datetime
from html import escape
from itertools import groupby
from pathlib import Path


def read(file):
    with file.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def plot(history, dest):
    data = read(history / "historic-b2.csv")
    events = read(history / "historic-events.csv")
    blocks = [list(g) for _, g in groupby(data, key=lambda r: r["cpu_s"])]
    flat = max(blocks, key=len)
    first, last = flat[0], flat[-1]
    origin = datetime.fromisoformat(first["utc_estimate"])

    def delta(value):
        return (datetime.fromisoformat(value) - origin).total_seconds()

    offsets = [float(r["offset_s"]) - float(first["offset_s"]) for r in data]
    duration = float(last["offset_s"]) - float(first["offset_s"])

    def x(t):
        return 94 + (t + 2) * 69.5

    def cpu(v):
        return 333 - v * 9

    def memory(v):
        return 468 - (v - 1200) * 0.47

    ink = "#16344e"
    muted = "#455d6b"
    green = "#007c70"
    rust = "#b24614"
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="535" viewBox="0 0 1120 535" role="img" aria-labelledby="title desc">',
        '<title id="title">B2 at 8 GHz on Windows</title>',
        '<desc id="desc">The process gained no measured CPU time over 92 samples. Other processes kept running. A volume shadow storage timeout occurred within this interval.</desc>',
        '<rect width="1120" height="535" fill="#fcfcfa"/>',
        '<g font-family="Segoe UI,Arial,sans-serif">',
    ]

    def text(x, y, words, color=ink, size=14, weight=400, anchor="start"):
        out.append(
            f'<text x="{x:.1f}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(words)}</text>'
        )

    def line(x1, y1, x2, y2, col="#d1dcde", w=1, dash="none"):
        out.append(
            f'<path d="M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}" stroke="{col}" stroke-width="{w}" stroke-dasharray="{dash}"/>'
        )

    def curve(key, y, color, div=1, zero=True):
        base = float(data[0][key]) if zero else 0
        coords = " ".join(
            f"{x(t):.2f},{y((float(r[key]) - base) / div):.2f}" for r, t in zip(data, offsets)
        )
        out.append(
            f'<polyline points="{coords}" stroke="{color}" stroke-width="3" stroke-linejoin="round" fill="none"/>'
        )

    text(32, 37, "The Windows pause at 8 GHz", ink, 25, 700)
    text(
        32,
        62,
        "Phase 1 · B2     /     CPU time since the start of this excerpt     /     event alignment is approximate",
        muted,
        16,
    )
    for left, label, color in [
        (34, "Solver CPU", ink),
        (210, "Host busy CPU", green),
        (429, "Solver RSS", "#8352a4"),
    ]:
        line(left, 91, left + 26, 91, color, 3)
        text(left + 35, 96, label, ink, 15)
    text(1067, 96, f"{duration:.3f} s of unchanged solver CPU", ink, 16, 700, "end")
    for y, h in [(149, 184), (359, 109)]:
        out.append(
            f'<rect x="{x(0):.1f}" y="{y}" width="{x(duration) - x(0):.1f}" height="{h}" fill="#e7edf1"/>'
        )
    for s in range(-2, 13, 2):
        line(x(s), 149, x(s), 468)
        text(x(s), 490, str(s).replace("-", "−"), muted, 14, 400, "middle")
    for amount in (0, 5, 10, 15, 20):
        line(x(-2), cpu(amount), x(12), cpu(amount))
        text(81, cpu(amount) + 5, f"{amount} s", muted, 14, 400, "end")
    for amount in (1200, 1300, 1400):
        line(x(-2), memory(amount), x(12), memory(amount))
        text(82, memory(amount) + 5, f"{amount:,}", muted, 14, 400, "end")
    text(34, 354, "MiB", muted, 14, 600)
    for t in (0, duration):
        line(x(t), 149, x(t), 468, ink, 1.2, "3 5")
    for event, name, align in [
        (events[0], "VSS start", "middle"),
        (events[1], "Storage timeout", "middle"),
        (events[2], "Shadow dismounts", "middle"),
    ]:
        xx = x(delta(event["time"]))
        line(xx, 141, xx, 468, rust, 1.4, "5 4")
        text(xx, 132, name, rust, 15, 600, align)
    curve("host_cpu_s", cpu, green)
    curve("cpu_s", cpu, ink)
    curve("rss_bytes", memory, "#8352a4", 2**20, False)
    text(
        565,
        519,
        "Seconds from the start of the CPU plateau  ·  01:01:07.837 UTC on 15 Dec 2026",
        muted,
        15,
        400,
        "middle",
    )
    out.append("</g></svg>")
    (dest / "pause.svg").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    plot(Path(sys.argv[1]), Path(sys.argv[2]))
