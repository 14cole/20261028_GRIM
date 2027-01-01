"""compare.py CHECKOUT SENTRI_RESULT GRIM.grim OUT_FOLDER [NAME]: GRIM's "Full wave" against the result file of SENTRi.

Prints for each frequency, elevation and polarization how many looks above -40 dBsm (in SENTRi) agree within 3 and 1 dB
and the largest difference, and draws level and difference over azimuth, one picture for each frequency and elevation.
The SENTRi file goes through GRIM's own loader and "SENTRi El→GRIM". NAME stands in the pictures in place of "SENTRi",
for a file in the same layout that does not come from it.
"""
import pathlib
import sys

CHECKOUT = str(pathlib.Path(sys.argv[1]).resolve())
sys.path[:0] = [CHECKOUT, CHECKOUT + "/tools/GHOST"]
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from GRIM_Backend.datasets.grid import RcsGrid  # noqa: E402

INK, SOFT, GRID, FULL = "#191919", "#666666", "#e4e4e4", "#257de0"
FLOOR = -40.0
plt.rcParams.update({"font.size": 12, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
                     "axes.edgecolor": "#b5b5b5", "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.8, "axes.titlesize": 13, "axes.titleweight": "bold"})


def table(grid):
    """{(GHz, elevation, polarization): {azimuth in hundredths of a degree from 0 to 360: field}}"""
    found, names = {}, [str(each) for each in grid.polarizations]
    for j, elevation in enumerate(np.asarray(grid.elevations, float)):
        for k, ghz in enumerate(np.asarray(grid.frequencies, float)):
            for p, name in enumerate(names):
                found[round(ghz, 4), round(elevation, 2), name] = {
                    round(float(azimuth) * 100) % 36000: complex(grid.rcs[i, j, k, p]) for i, azimuth in enumerate(grid.azimuths)}
    return found


def level(field):
    return 20 * np.log10(np.maximum(np.abs(field), 1e-10))


def main():
    sentri, grim = table(RcsGrid.read_SENTRi(sys.argv[2]).convert_sentri_elevation_to_grim()), table(RcsGrid.load(sys.argv[3]))
    out, other = pathlib.Path(sys.argv[4]), (sys.argv[5:] or ["SENTRi"])[0]
    out.mkdir(parents=True, exist_ok=True)
    both, every = sorted(set(sentri) & set(grim)), []
    print("in both files:", sorted({key[:2] for key in both}))
    for ghz, elevation in sorted({key[:2] for key in both}):
        figure, axes = plt.subplots(2, 2, figsize=(14.5, 8.8), layout="constrained", sharex=True, sharey="row", height_ratios=(1.15, 1))
        for column, name in enumerate(("VV", "HH")):
            one, two = sentri[ghz, elevation, name], grim[ghz, elevation, name]
            # from the tail (-90) over the side (0) to the nose (90) and on to the tail again
            some = sorted(set(one) & set(two), key=lambda each: (each + 9000) % 36000)
            angle = np.array([(each + 9000) % 36000 / 100 - 90 for each in some])
            a, b = (np.array([each[k] for k in some]) for each in (one, two))
            strong, off = level(a) > FLOOR, level(b) - level(a)
            every.append(off[strong])
            at = np.argmax(np.where(strong, np.abs(off), 0))
            print(f"{ghz:g} GHz, elevation {elevation:g}, {name}: {strong.sum()} of {len(some)} looks above {FLOOR:g} dBsm; "
                  f"{np.mean(np.abs(off[strong]) < 3):.1%} within 3 dB, {np.mean(np.abs(off[strong]) < 1):.1%} within 1 dB, most "
                  f"{np.abs(off[strong]).max():.1f} dB at azimuth {angle[at]:g} ({level(a)[at]:.1f} dBsm), mean {off[strong].mean():+.2f} dB")
            top, below = axes[:, column]
            high = np.ceil(level(a).max() / 5) * 5
            top.axhspan(-90, FLOOR, color="#f1f1f1", zorder=0, lw=0)
            top.plot(angle, level(a), color=INK, lw=4.2, alpha=0.28, solid_capstyle="round", label=other)
            top.plot(angle, level(b), color=FULL, lw=2, label="GRIM, Full wave")
            below.axhspan(-3, 3, color="#ebebeb", zorder=0, lw=0, label="Within 3 dB")
            below.axhline(0, color="#b5b5b5", lw=1)
            below.plot(angle, off, color=FULL, lw=2, alpha=0.28)
            below.plot(angle, np.where(strong, off, np.nan), color=FULL, lw=2)
            top.set_title(f"{name}: level", loc="left")
            below.set_title(f"{name}: GRIM less the other (faded: below {FLOOR:g} dBsm)", loc="left")
            below.set_xlabel("Azimuth (deg), 90 at the nose")
            top.set(ylim=(max(high - 65, -60), high + 2), xlim=(angle.min(), angle.max()))
        axes[0, 0].set(ylabel="dBsm", xticks=np.arange(-90, angle.max() + 1, 30))
        axes[1, 0].set(ylabel="dB", ylim=(-12, 12), yticks=range(-12, 13, 3))
        figure.suptitle(f"Test vehicle with canards at {ghz:g} GHz, elevation {elevation:g}", x=0.01, ha="left", fontsize=14, fontweight="bold")
        marks = [mark for axis in axes[:, 0] for mark in axis.get_legend_handles_labels()[0]]
        figure.legend(handles=marks, loc="outside lower center", ncols=3, frameon=False, fontsize=12)
        figure.savefig(out / f"{ghz:g}GHz_elevation_{elevation:g}.png", dpi=130, facecolor="white")
        plt.close(figure)
    every = np.abs(np.concatenate(every))
    print(f"together: {len(every)} looks, {np.mean(every < 3):.1%} within 3 dB, {np.mean(every < 1):.1%} within 1 dB, most {every.max():.1f} dB")


if __name__ == "__main__":
    main()
