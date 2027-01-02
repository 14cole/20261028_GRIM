"""over_azimuth.py FULL_WAVE.npz PO.npz ELEVATION SINGLE AVERAGE DEGREES OUT.png "TITLE" ["NAME OF THE PO RUN"]

Level and difference over azimuth of PO against GRIM's Full Wave equations, single looks and averages of the power over DEGREES of azimuth.
Drawn in full color where PO itself shows at least SINGLE (single looks) or AVERAGE (averages) dBsm, pale below. Files: F (724, 2), VV and HH
in meters, elevation 0, 10, 20 and 30 degrees with 181 azimuths from the nose to the tail each."""
import sys

import numpy as np

INK, SOFT, GRID, PO = "#1f1f1f", "#5c5c5c", "#e4e4e4", "#f47230"


def power(path, elevation):
    return 4 * np.pi * np.abs(np.load(path)["F"][:, :2]).reshape(4, 181, 2)[int(elevation) // 10] ** 2


def averaged(p, degrees):
    half = .5 * (p[1:] + p[:-1]); total = np.cumsum(np.concatenate([np.zeros((1, 2)), half]), 0)
    return (total[degrees:] - total[:-degrees]) / degrees, np.arange(181 - degrees) + degrees / 2


def main(full, po, elevation, single, average, degrees, out, title, name="PO", floor=-40.0):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 12, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
                         "axes.edgecolor": "#b5b5b5", "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                         "grid.color": GRID, "grid.linewidth": .8})
    level = lambda p: 10 * np.log10(np.maximum(p, 1e-30))
    single, average, degrees = float(single), float(average), int(degrees)
    a, b = power(full, elevation), power(po, elevation)
    looks = [("Single looks", level(a), level(b), np.arange(181.0), single)]
    (x, mid), (y, _) = averaged(a, degrees), averaged(b, degrees)
    looks.append((f"Averages over {degrees} degrees", level(x), level(y), mid, average))
    figure, axes = plt.subplots(4, 2, figsize=(14.5, 11.5), layout="constrained", sharex=True, sharey="row", height_ratios=[2.3, 1, 1.7, 1])
    high = np.ceil((level(a).max() + 2) / 10) * 10
    for column, pol in enumerate(("VV", "HH")):
        for row, (what, right, mine, at, least) in enumerate(looks):
            top, below = axes[2 * row, column], axes[2 * row + 1, column]
            trusted = mine[:, column] >= least; off = mine[:, column] - right[:, column]; up = (right[:, column] >= floor) | (mine[:, column] >= floor)
            top.axhspan(high - 80, floor, color="#f3f3f3", zorder=0, lw=0)
            top.plot(at, right[:, column], color=INK, lw=4.4, alpha=.28, solid_capstyle="round", label="GRIM's Full Wave equations (test script, not part of GRIM)")
            top.plot(at, mine[:, column], color=PO, lw=1.3, alpha=.38, label=f"{name}, below its limit")
            top.plot(at, np.where(trusted, mine[:, column], np.nan), color=PO, lw=2.6, marker="o", ms=2.6, label=f"{name}, at its limit or above")
            top.axhline(least, color=PO, lw=1, ls=(0, (5, 4)))
            top.text(2, least + 1, f"limit {least:g} dBsm", ha="left", va="bottom", color=SOFT, fontsize=11)
            top.set(ylim=(high - 80 + 10, high), xlim=(0, 180), xticks=range(0, 181, 30))
            top.set_title(f"{pol}: {what[0].lower() + what[1:]}", loc="left", fontsize=13, fontweight="bold")
            right_ones = np.abs(off[trusted]) <= 3
            below.axhspan(-3, 3, color="#ebebeb", zorder=0, lw=0); below.axhline(0, color="#b5b5b5", lw=1)
            clipped = np.clip(off, -14, 14)
            below.plot(at, np.where(up, clipped, np.nan), color=PO, lw=1.3, alpha=.38)
            below.plot(at, np.where(trusted, clipped, np.nan), color=PO, lw=2.6, marker="o", ms=2.6)
            below.set(ylim=(-15, 15), yticks=(-12, -6, -3, 0, 3, 6, 12)); below.set_yticklabels(["-12", "-6", "", "0", "", "6", "12"])
            inside = np.abs(off[up & ~trusted]) <= 3
            below.set_title(f"PO less Full Wave: {right_ones.sum()} of {len(right_ones)} within 3 dB at the limit or above, {inside.sum()} of {len(inside)} below it", loc="left", fontsize=12)
            print(f"{pol}, {what}: at {least:g} dBsm or more {right_ones.sum()} of {len(right_ones)} within 3 dB, farthest {np.abs(off[trusted]).max() if trusted.any() else 0:.1f}; below {inside.sum()} of {len(inside)}")
        axes[3, column].set_xlabel("Angle off the nose in azimuth (deg)")
    for row in (0, 2): axes[row, 0].set_ylabel("dBsm")
    for row in (1, 3): axes[row, 0].set_ylabel("dB off")
    figure.suptitle(title, x=.01, ha="left", fontsize=14.5, fontweight="bold")
    handles, names = axes[0, 0].get_legend_handles_labels()
    legend = figure.legend(handles, names, loc="outside lower center", ncols=3, frameon=False, fontsize=12,
                           title=f"Gray band: within 3 dB. Differences beyond 14 dB are drawn at 14. None is drawn where both lie below {floor:g} dBsm.", title_fontsize=11)
    legend.get_title().set_color(SOFT)
    figure.savefig(out, dpi=130, facecolor="white")


if __name__ == "__main__":
    main(*sys.argv[1:])
