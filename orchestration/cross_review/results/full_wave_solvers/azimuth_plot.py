"""azimuth_plot.py OUT.png "TITLE" EL POL REFERENCE.npz "NAME=FILE.npz" ...: level, and difference to the reference, over azimuth.

EL is 0, 10, 20 or 30; POL VV or HH. Differences are drawn only where the reference lies at or above -40 dBsm; a cross
marks each look that counts as missed. A reference written REVERSED:FILE runs from the nose to the tail.
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

out, title, el, pol, ref, *runs = sys.argv[1:]
INK, MUTED, GRID, COLORS = "#191919", "#666666", "#e7e7e7", ["#257de0", "#e8692c", "#12a594"]


def level(path):
    back = path.startswith("REVERSED:")
    f = np.load(path.removeprefix("REVERSED:"))["F"][:, :2].reshape(4, 181, 2)
    f = (f[:, ::-1] if back else f)[int(el) // 10, ::-1, int(pol == "HH")]
    return 20 * np.log10(np.maximum(np.abs(f), 1e-30)) + 10 * np.log10(4 * np.pi)


x, b = np.arange(181), level(ref)
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False})
fig, (top, *low) = plt.subplots(1 + len(runs), 1, sharex=True, figsize=(10, 3.4 + 1.35 * len(runs)), layout="constrained",
                                height_ratios=[2.5] + [1] * len(runs))
top.plot(x, b, color=INK, lw=2.6, label="Reference", zorder=1)
for axis, run, color in zip(low, runs, COLORS):
    name, path = run.split("=", 1)
    a = level(path)
    miss = np.where(b >= -40, np.abs(a - b) > 3, a >= -40)
    top.plot(x, a, color=color, lw=1.3, label=name, zorder=3)
    axis.axhspan(-3, 3, color="#f3f3f3", lw=0)
    axis.axhline(0, color=GRID, lw=1)
    off = np.where(b >= -40, a - b, np.nan)
    axis.plot(x, off, color=color, lw=1.6, marker="o", ms=1.6)
    bad = np.flatnonzero(miss)
    axis.plot(x[bad], np.clip(a - b, -9.5, 9.5)[bad], "x", color=INK, ms=6, mew=1.4)
    axis.set(ylim=(-10, 10), yticks=(-6, -3, 0, 3, 6), ylabel="dB")
    axis.set_title(f"{name}, minus reference: {len(bad)} of 181 looks missed", loc="left", fontsize=10, color=INK)
top.axhline(-40, color=MUTED, lw=1, ls=(0, (4, 3)))
top.text(181, -39.6, "-40", color=MUTED, va="bottom", ha="right")
top.set(ylabel="dBsm", ylim=(-60, max(b.max() + 10, 0)))
top.set_title(title, loc="left", fontsize=12, fontweight="bold")
top.legend(loc="upper left", ncols=4, frameon=False, labelcolor=INK, fontsize=9)
for axis in (top, *low):
    axis.grid(axis="both", color=GRID, lw=.6)
    axis.set_axisbelow(True)
low[-1].set(xlabel="Azimuth from the nose, degrees", xlim=(0, 181), xticks=range(0, 181, 15))
fig.savefig(out, dpi=150)
