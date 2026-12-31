"""azimuth_plot.py REFERENCES SOLVED NAME:GHZ:CASE:SIZE ELEVATION OUT.png [TITLE]: level and difference over azimuth.

REFERENCES holds what coated_refs.py wrote, SOLVED what coated_vehicles.py saved (full wave and PO). The angle is counted from
the nose; ELEVATION is 0, 10, 20 or 30.
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, SOFT, GRID, FULL, PO = "#191919", "#666666", "#e4e4e4", "#257de0", "#f47230"
plt.rcParams.update({"figure.dpi": 100, "font.size": 12, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "axes.edgecolor": "#b5b5b5",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .8, "axes.titlesize": 13, "axes.titleweight": "bold"})


def main():
    references, solved, run, elevation, out, *title = sys.argv[1:]
    name, ghz, case, size = run.split(":")
    row = slice(181 * (int(elevation) // 10), 181 * (int(elevation) // 10 + 1))
    exact = np.load(f"{references}/{name}_{size}_{ghz}_{case}.npz")["level"][row]
    level = {way: (20 * np.log10(np.abs(np.load(f"{solved}/{name}_{ghz}_{case}_{way}.npz")["F"])) + 10 * np.log10(4 * np.pi))[row] for way in ("PO", "full_wave")}
    angle = np.arange(181.0)
    figure, axes = plt.subplots(2, 2, figsize=(14.5, 8.8), layout="constrained", sharex=True, sharey="row", height_ratios=(1.15, 1))
    for column, pol in enumerate(("VV", "HH")):
        top, below = axes[:, column]
        top.plot(angle, exact[:, column], color=INK, lw=4.2, alpha=.28, solid_capstyle="round", label="Reference (separate solver, not part of GRIM)")
        below.axhspan(-3, 3, color="#ebebeb", zorder=0, lw=0, label="Within 3 dB of the reference")
        below.axhline(0, color="#b5b5b5", lw=1)
        for way, color, label in (("PO", PO, "GRIM, PO"), ("full_wave", FULL, "GRIM, full wave")):
            mine = level[way][:, column]
            top.plot(angle, mine, color=color, lw=2, label=label)
            below.plot(angle, mine - exact[:, column], color=color, lw=2)
            print(f"{pol}, {label}: within 3 dB {np.mean(np.abs(mine - exact[:, column]) < 3):.0%}, most {np.abs(mine - exact[:, column]).max():.1f} dB")
        top.set_title(f"{pol}: level", loc="left")
        below.set_title(f"{pol}: GRIM less reference", loc="left")
        below.set_xlabel("Angle off the nose in azimuth (deg)")
    high = np.ceil(exact.max() / 5) * 5
    axes[0, 0].set(ylabel="dBsm", ylim=(high - 55, high + 2), xlim=(0, 180), xticks=range(0, 181, 30))
    axes[1, 0].set(ylabel="dB", ylim=(-21, 21), yticks=range(-20, 21, 5))
    figure.suptitle(" ".join(title) or f"{name}, {ghz} GHz, elevation {elevation} deg, {case}", x=.01, ha="left", fontsize=14, fontweight="bold")
    marks = [mark for axis in axes[:, 0] for mark in axis.get_legend_handles_labels()[0]]
    figure.legend(handles=marks, loc="outside lower center", ncols=4, frameon=False, fontsize=12)
    figure.savefig(out, dpi=130, facecolor="white")


if __name__ == "__main__":
    main()
