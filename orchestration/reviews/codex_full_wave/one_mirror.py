"""one_mirror.py: Codex's solver on the vehicle with one tail fin removed, against a separate solution and PO.

one_mirror.py po CHECKOUT SEVEN.npy GHZ OUT.npz            PO of GRIM on the same drawing
one_mirror.py table OWN.npz CASE                           Codex's two meshes against OWN.npz; CASE such as pec-6 or all-3
one_mirror.py same OWN.npz CASE COARSE.npz                 is the miss of Codex's finer mesh the one that my coarse triangles give?
one_mirror.py plot OWN.npz CASE PO.npz OUT.png TITLE       level and difference over azimuth at elevation 0

``seven_fins.py`` draws SEVEN.npy. OWN.npz comes from ``accuracy_goal/mirrored.py``, which solves with the equations of GRIM's
"Full wave" on triangles of its own; mine lie in ``one_mirror/``. All fields: 724 looks, elevations 0, 10, 20 and 30, each from the nose to the tail; VV, HH.
"""
import os
import pathlib
import struct
import sys
import tempfile

import numpy as np

from handoff import codex, level, missed, told

INK, SOFT, GRID, FULL, PO = "#191919", "#666666", "#e4e4e4", "#257de0", "#f47230"


def po(tree, mesh, ghz, out):
    sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    t, work = np.load(mesh) @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]]), pathlib.Path(tempfile.mkdtemp())
    rows = np.zeros(len(t), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    rows["v"] = t
    (work / "a.stl").write_bytes(b"\0" * 80 + struct.pack("<I", len(t)) + rows.tobytes())
    said = estimate_body_from_mesh(str(work / "a.stl"), units="meters", output_grim=str(work / "a.grim"), frequencies_ghz=[ghz],
                                   azimuths_deg=list(np.arange(-90.0, 91.0)), elevations_deg=[0.0, 10.0, 20.0, 30.0])
    field = np.asarray(RcsGrid.load(said["output"]).rcs)[::-1, :, 0, :2] / np.sqrt(4 * np.pi)
    np.savez(out, F=field.transpose(1, 0, 2).reshape(-1, 2))


def table(own, case):
    right, large = level(np.load(own)["F"]), codex("pairs")
    for name, grid in (("coarse", "A"), ("finer", "B")):
        mine = level(large[f"seven-{case}-{grid}"][:, :2])
        print(f"{case}, {name} mesh against the separate solution: {told(mine, right)}; mean {np.mean((mine - right)[right >= -40]):+.2f} dB")
    print(f"{case}, its two meshes against each other: {told(*(level(large[f'seven-{case}-{g}'][:, :2]) for g in 'AB'))}")
    a, b = (level(large[f"seven-{case}-{g}"][:, :2]) for g in "AB")
    both = missed(a, right) & missed(b, right)
    print(f"{case}: both meshes miss {both.sum()} of them together; levels there {np.sort(right[both]).round(1)[::-1][:12]}")


def same(own, case, coarse):
    fine, mine, his = np.load(own)["F"], np.load(coarse)["F"], codex("pairs")[f"seven-{case}-B"][:, :2]
    right, a, b = (level(f) for f in (fine, mine, his))
    print(f"{case}, my coarse triangles against my fine ones: {told(a, right)}")
    print(f"{case}, Codex's finer mesh against my fine ones:  {told(b, right)}")
    print(f"{case}, Codex's finer mesh against my coarse one: {told(b, a)}")
    x, y = (mine - fine).ravel(), (his - fine).ravel()
    print(f"missed by both: {(missed(a, right) & missed(b, right)).sum()}; the two errors as complex fields: "
          f"{abs(np.vdot(x, y)) / np.sqrt(np.vdot(x, x).real * np.vdot(y, y).real):.2f} alike (1 = the same)")


def plot(own, case, po_file, out, title, floor=-40.0):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"figure.dpi": 100, "font.size": 12, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
                         "axes.edgecolor": "#b5b5b5", "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
                         "grid.linewidth": .8, "axes.titlesize": 13, "axes.titleweight": "bold"})
    right = level(np.load(own)["F"])[:181]
    ways = (("PO", PO, level(np.load(po_file)["F"])[:181]), ("Codex's solver", FULL, level(codex("pairs")[f"seven-{case}-B"][:181, :2])))
    angle = np.arange(181.0)
    figure, axes = plt.subplots(2, 2, figsize=(14.5, 8.8), layout="constrained", sharex=True, sharey="row", height_ratios=(1.15, 1))
    high = np.ceil(right.max() / 5) * 5
    for column, pol in enumerate(("VV", "HH")):
        top, below = axes[:, column]
        weak = right[:, column] < floor
        top.axhspan(high - 75, floor, color="#f1f1f1", zorder=0, lw=0)
        top.text(90, floor - 1, f"below {floor:g} dBsm", ha="center", va="top", color=SOFT, fontsize=11)
        top.plot(angle, right[:, column], color=INK, lw=4.2, alpha=.28, solid_capstyle="round", label="Separate full-wave solution")
        below.axhspan(-3, 3, color="#ebebeb", zorder=0, lw=0, label="Within 3 dB of it")
        below.axhline(0, color="#b5b5b5", lw=1)
        for label, color, mine in ways:
            off = np.where(weak, np.nan, mine[:, column] - right[:, column])
            top.plot(angle, mine[:, column], color=color, lw=2 if color == FULL else 1.5, label=label)
            below.plot(angle, off, color=color, lw=2 if color == FULL else 1.5)
            print(f"{pol}, {label}: {np.mean(np.abs(off[~weak]) <= 3):.1%} of {(~weak).sum()} looks above {floor:g} dBsm within 3 dB, "
                  f"{np.mean(np.abs(off[~weak]) <= 1):.1%} within 1, most {np.abs(off[~weak]).max():.1f} dB")
        top.set_title(f"{pol}: level", loc="left")
        below.set_title(f"{pol}: less the separate solution (gaps: below {floor:g} dBsm)", loc="left")
        below.set_xlabel("Angle off the nose in azimuth (deg)")
    axes[0, 0].set(ylabel="dBsm", ylim=(high - 75, high + 2), xlim=(0, 180), xticks=range(0, 181, 30))
    axes[1, 0].set(ylabel="dB", ylim=(-25, 25), yticks=(-20, -10, -3, 3, 10, 20))
    figure.suptitle(title, x=.01, ha="left", fontsize=14, fontweight="bold")
    marks = [mark for axis in axes[:, 0] for mark in axis.get_legend_handles_labels()[0]]
    figure.legend(handles=marks, loc="outside lower center", ncols=4, frameon=False, fontsize=12)
    figure.savefig(out, dpi=130, facecolor="white")


if __name__ == "__main__":
    what, given = sys.argv[1], sys.argv[2:]
    if what == "po":
        po(pathlib.Path(given[0]).resolve(), given[1], float(given[2]), os.path.abspath(given[3]))
    else:
        {"table": table, "same": same, "plot": plot}[what](*given)
