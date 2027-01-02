"""over_azimuth.py EXACT.npz OUT.png ELEVATION "TITLE" "NAME=FILE.npz" …: level and difference over azimuth on the round body.

EXACT.npz comes from round_body.py exact, the others from flat_triangles.py (azimuth from the nose to the tail, elevations 0,
10, 20 and 30). "NAME=EXACT.npz" gives another reference its name. A file written REVERSED:FILE runs from the tail to the nose in each elevation. Colors: PO is orange in all my
pictures and GRIM's Full Wave blue, so that stays here; a trial is aqua, Codex's solver violet.
"""
import sys

import numpy as np

INK, SOFT, GRID = "#1f1f1f", "#5c5c5c", "#e4e4e4"
COLORS = {"today": "#257de0", "trial": "#00b894", "Codex": "#8f5bd6"}


def level(name, elevation):
    back = name.startswith("REVERSED:")
    field = np.load(name.removeprefix("REVERSED:"))["F"][:, :2].reshape(4, 181, 2)
    field = (field[:, ::-1] if back else field)[int(elevation) // 10]
    return 20 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10 * np.log10(4 * np.pi)


def main(exact, out, elevation, title, *ways, floor=-40.0):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 12, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
                         "axes.edgecolor": "#b5b5b5", "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                         "grid.color": GRID, "grid.linewidth": .8})
    told, _, exact = exact.rpartition("=")
    right, angle = level(exact, elevation), np.arange(181.0)
    ways = [(name, level(file, elevation)) for name, file in (way.split("=", 1) for way in ways)]
    figure, axes = plt.subplots(1 + len(ways), 2, figsize=(14.5, 4.6 + 1.75 * len(ways)), layout="constrained", sharex=True, sharey="row",
                                height_ratios=[2.6] + [1] * len(ways), squeeze=False)
    high = np.ceil((right.max() + 2) / 10) * 10
    for column, pol in enumerate(("VV", "HH")):
        top, *below = axes[:, column]
        up = right[:, column] >= floor
        top.axhspan(high - 80, floor, color="#f3f3f3", zorder=0, lw=0)
        top.text(178, floor - 1, f"below {floor:g} dBsm", ha="right", va="top", color=SOFT, fontsize=11)
        top.plot(angle, right[:, column], color=INK, lw=4.6, alpha=.28, solid_capstyle="round", label=told or "Exact (GHOST, round body)")
        top.set_title(f"{pol}, elevation {elevation}", loc="left", fontsize=13, fontweight="bold")
        for axis, (name, mine) in zip(below, ways):
            color = next(c for key, c in COLORS.items() if key in name)
            off = mine[:, column] - right[:, column]
            bad = np.where(up, np.abs(off) > 3, mine[:, column] >= floor)
            top.plot(angle, mine[:, column], color=color, lw=1.6, label=name)
            axis.axhspan(-3, 3, color="#ebebeb", zorder=0, lw=0)
            axis.axhline(0, color="#b5b5b5", lw=1)
            axis.plot(angle, np.where(up, off, np.nan), color=color, lw=2)
            axis.plot(angle[bad], np.clip(off[bad], -9.3, 9.3), "x", color=INK, ms=7, mew=1.6)
            axis.set_title(f"{name}: {bad.sum()} of 181 looks missed (×)", loc="left", fontsize=12)
            axis.set(ylim=(-10, 10), yticks=(-6, -3, 0, 3, 6))
            print(f"{pol}, {name}: {bad.sum()} of 181 missed, {np.mean(np.abs(off[up]) <= 3):.1%} of {up.sum()} looks at {floor:g} dBsm or more within 3 dB, most {np.abs(off[up]).max():.1f} dB")
        below[-1].set_xlabel("Angle off the nose in azimuth (deg)")
    axes[0, 0].set(ylabel="dBsm", ylim=(high - 80, high), xlim=(0, 180), xticks=range(0, 181, 30))
    for axis in axes[1:, 0]:
        axis.set_ylabel("dB off")
    figure.suptitle(title, x=.01, ha="left", fontsize=14.5, fontweight="bold")
    handles, names = axes[0, 0].get_legend_handles_labels()
    it = "reference" if told else "exact level"
    note = f"× missed: more than 3 dB off, or above {floor:g} dBsm where the {it} lies below it. No line where the {it} is below {floor:g} dBsm."
    legend = figure.legend(handles, names, loc="outside lower center", ncols=3 if len(names) < 4 else 2, frameon=False, fontsize=12, title=note, title_fontsize=11)
    legend.get_title().set_color(SOFT)
    figure.savefig(out, dpi=130, facecolor="white")


if __name__ == "__main__":
    main(*sys.argv[1:])
