"""Plot observed worker intervals on the first paired airfoil sweep."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator


def draw(axis, series, title, color):
    rows = series["intervals"]
    for row in rows:
        start, end = row["start"], row["end"]
        axis.barh(row["frequency"], end - start, left=start, height=0.55,
                  linewidth=0, color=color)
    axis.axvline(series["seconds"], linewidth=1.0, linestyle="--", color="#475569")
    axis.set_title(title, fontsize=13, loc="left", fontweight="bold", pad=10)
    axis.set_xlabel("Seconds from pressing Run")
    axis.xaxis.set_major_locator(MultipleLocator(60))
    axis.grid(axis="x", color="#dce1e7", linewidth=0.7)
    axis.set_axisbelow(True)
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.tick_params(axis="both", length=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    a, b = [json.loads((p / "analysis.json").read_text()) for p in (args.release, args.candidate)]
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.5), sharex=True, sharey=True)
    draw(left, a, "Released scheduler", "#375879")
    draw(right, b, "Revised scheduler", "#067e72")
    left.set_yticks(range(1, 11))
    left.set_ylabel("Frequency (GHz)")
    left.set_xlim(0, max(a["seconds"], b["seconds"]) * 1.04)
    fig.suptitle("Desktop airfoil sweep from 1 to 10 GHz", x=0.068, ha="left", fontsize=16)
    fig.text(.068, .014, "Each bar spans actual worker entry to exit. The dashed line marks the end of the run.",
             ha="left", fontsize=10, color="#465466")
    fig.tight_layout(rect=(0, .052, 1, .955))
    fig.savefig(args.output, dpi=165, bbox_inches="tight")
