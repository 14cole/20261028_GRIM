"""edges_plot.py REFERENCE.npz TODAY.npz WITH.npz LABEL ELEVATION OUT.png TITLE [floor=-40] [today=LABEL]: level and difference over azimuth, Full wave as it is and with
finer triangles at edges. The files hold complex fields F in meters for 181 azimuths from the nose to the tail at elevations 0, 10, 20 and 30, VV and HH.
Looks at which the reference lies below the floor are drawn faded.
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, SOFT, GRID, FULL, FINER = "#191919", "#666666", "#e4e4e4", "#257de0", "#00b894"
plt.rcParams.update({"figure.dpi": 100, "font.size": 12, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "axes.edgecolor": "#b5b5b5",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .8, "axes.titlesize": 13, "axes.titleweight": "bold"})


def level(field):
    return 20 * np.log10(np.abs(field)) + 10 * np.log10(4 * np.pi)


def main():
    reference, today, better, label, elevation, out, title = sys.argv[1:8]
    option = dict(each.split("=", 1) for each in sys.argv[8:])
    floor = float(option.get("floor", -40))
    row = slice(181 * (int(elevation) // 10), 181 * (int(elevation) // 10 + 1))
    exact = level(np.load(reference)["F"][row])
    ways = ((option.get("today", "Full wave as it is"), FULL, level(np.load(today)["F"][row])), (label, FINER, level(np.load(better)["F"][row])))
    angle = np.arange(181.0)
    figure, axes = plt.subplots(2, 2, figsize=(14.5, 8.8), layout="constrained", sharex=True, sharey="row", height_ratios=(1.15, 1))
    high = np.ceil(exact.max() / 5) * 5
    for column, pol in enumerate(("VV", "HH")):
        top, below = axes[:, column]
        weak = exact[:, column] < floor
        top.axhspan(high - 70, floor, color="#f1f1f1", zorder=0, lw=0)
        top.text(90, floor - 1, f"below {floor:g} dBsm", ha="center", va="top", color=SOFT, fontsize=11)
        top.plot(angle, exact[:, column], color=INK, lw=4.2, alpha=.28, solid_capstyle="round", label="Reference (much finer triangles)")
        below.axhspan(-3, 3, color="#ebebeb", zorder=0, lw=0, label="Within 3 dB of the reference")
        below.axhline(0, color="#b5b5b5", lw=1)
        for label, color, mine in ways:
            off = mine[:, column] - exact[:, column]
            top.plot(angle, mine[:, column], color=color, lw=2, label=label)
            below.plot(angle, off, color=color, lw=2, alpha=.28)
            below.plot(angle, np.where(weak, np.nan, off), color=color, lw=2)
            print(f"{pol}, {label}: {weak.sum()} looks below {floor:g} dBsm; within 3 dB {np.mean(np.abs(off) < 3):.0%} of all, "
                  f"{np.mean(np.abs(off[~weak]) < 3):.0%} of those above, most {np.abs(off).max():.1f} dB, above {np.abs(off[~weak]).max():.1f} dB")
        top.set_title(f"{pol}: level", loc="left")
        below.set_title(f"{pol}: less reference (faded: reference below {floor:g} dBsm)", loc="left")
        below.set_xlabel("Angle off the nose in azimuth (deg)")
    axes[0, 0].set(ylabel="dBsm", ylim=(high - 70, high + 2), xlim=(0, 180), xticks=range(0, 181, 30))
    axes[1, 0].set(ylabel="dB", ylim=(-13, 13), yticks=(-12, -9, -6, -3, 0, 3, 6, 9, 12))
    figure.suptitle(title, x=.01, ha="left", fontsize=14, fontweight="bold")
    marks = [mark for axis in axes[:, 0] for mark in axis.get_legend_handles_labels()[0]]
    figure.legend(handles=marks, loc="outside lower center", ncols=4, frameon=False, fontsize=12)
    figure.savefig(out, dpi=130, facecolor="white")


if __name__ == "__main__":
    main()
