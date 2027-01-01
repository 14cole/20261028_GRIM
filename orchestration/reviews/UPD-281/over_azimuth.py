"""over_azimuth.py solve CHECKOUT MESH.npy GHZ OUT.npz
over_azimuth.py plot EXACT.npz BEFORE.npz NOW.npz OUT.png TITLE [floor=-40]

"Solve the round body with GHOST" on the plain round body, level and difference over azimuth, before and now. MESH holds
triangles in inches with the nose toward +z, EXACT the field that round_po.py "exact" makes with GHOST for the true shape:
361 azimuths from -90 to 90 at elevation 0, VV and HH. Azimuth 90 is the nose.
"""
import pathlib
import struct
import sys
import tempfile

import numpy as np

AZ = np.arange(-90.0, 90.01, 0.5)
INK, SOFT, GRID, BEFORE, NOW = "#191919", "#666666", "#e4e4e4", "#257de0", "#00b894"


def level(field):
    return 20 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10 * np.log10(4 * np.pi)


def solve(tree, mesh, ghz, out):
    sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    t, work = np.load(mesh) @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]]), pathlib.Path(tempfile.mkdtemp())
    rows = np.zeros(len(t), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    rows["v"] = t
    (work / "a.stl").write_bytes(b"\0" * 80 + struct.pack("<I", len(t)) + rows.tobytes())
    said = estimate_body_from_mesh(str(work / "a.stl"), units="inches", output_grim=str(work / "a.grim"), frequencies_ghz=[ghz],
                                   azimuths_deg=list(AZ), elevations_deg=[0.0], round_body=True)
    np.savez(out, F=np.asarray(RcsGrid.load(said["output"]).rcs)[:, 0, 0, :2] / np.sqrt(4 * np.pi))


def plot(exact, before, now, out, title, floor=-40.0):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"figure.dpi": 100, "font.size": 12, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
                         "axes.edgecolor": "#b5b5b5", "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
                         "grid.linewidth": .8, "axes.titlesize": 13, "axes.titleweight": "bold"})
    right, *ways = (level(np.load(each)["F"]) for each in (exact, before, now))
    angle = 90.0 - AZ                                                     # off the nose
    figure, axes = plt.subplots(2, 2, figsize=(14.5, 8.8), layout="constrained", sharex=True, sharey="row", height_ratios=(1.15, 1))
    high = np.ceil(right.max() / 5) * 5
    for column, pol in enumerate(("VV", "HH")):
        top, below = axes[:, column]
        weak = right[:, column] < floor
        top.axhspan(high - 70, floor, color="#f1f1f1", zorder=0, lw=0)
        top.text(90, floor - 1, f"below {floor:g} dBsm", ha="center", va="top", color=SOFT, fontsize=11)
        top.plot(angle, right[:, column], color=INK, lw=4.2, alpha=.28, solid_capstyle="round", label="Exact (GHOST, true shape)")
        below.axhspan(-3, 3, color="#ebebeb", zorder=0, lw=0, label="Within 3 dB of the exact level")
        below.axhline(0, color="#b5b5b5", lw=1)
        for label, color, mine in zip(("Before", "Now"), (BEFORE, NOW), ways):
            off = mine[:, column] - right[:, column]
            top.plot(angle, mine[:, column], color=color, lw=2, label=label)
            below.plot(angle, off, color=color, lw=2, alpha=.28)
            below.plot(angle, np.where(weak, np.nan, off), color=color, lw=2)
            print(f"{pol}, {label}: {np.mean(np.abs(off[~weak]) < 3):.1%} of {(~weak).sum()} looks above {floor:g} dBsm within 3 dB, "
                  f"{np.mean(np.abs(off[~weak]) < 1):.1%} within 1, most {np.abs(off[~weak]).max():.1f} dB")
        top.set_title(f"{pol}: level", loc="left")
        below.set_title(f"{pol}: less the exact level (faded: exact level below {floor:g} dBsm)", loc="left")
        below.set_xlabel("Angle off the nose in azimuth (deg)")
    axes[0, 0].set(ylabel="dBsm", ylim=(high - 70, high + 2), xlim=(0, 180), xticks=range(0, 181, 30))
    axes[1, 0].set(ylabel="dB", ylim=(-13, 13), yticks=(-12, -9, -6, -3, 0, 3, 6, 9, 12))
    figure.suptitle(title, x=.01, ha="left", fontsize=14, fontweight="bold")
    marks = [mark for axis in axes[:, 0] for mark in axis.get_legend_handles_labels()[0]]
    figure.legend(handles=marks, loc="outside lower center", ncols=4, frameon=False, fontsize=12)
    figure.savefig(out, dpi=130, facecolor="white")


if __name__ == "__main__":
    if sys.argv[1] == "solve":
        solve(pathlib.Path(sys.argv[2]).resolve(), sys.argv[3], float(sys.argv[4]), sys.argv[5])
    else:
        plot(*sys.argv[2:7], *(float(each.split("=")[1]) for each in sys.argv[7:]))
