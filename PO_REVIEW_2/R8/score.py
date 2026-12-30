"""Recompute counts and figures without rerunning either reference solver."""
from collections import defaultdict
import csv
from pathlib import Path
import os
os.environ.update(MPLBACKEND="Agg", OPENBLAS_NUM_THREADS="1")
import numpy as np
import matplotlib.pyplot as plt
from corner import AZ, EL, F

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / name).open() as fp:
        yield from csv.DictReader(fp)


def key(r):
    return float(r["az_deg"]), float(r["el_deg"]), float(r["f_GHz"]), r["pol"]


def level(r, prefix=""):
    amp = complex(float(r[prefix+"real_m"]), float(r[prefix+"imag_m"]))
    return 10*np.log10(4*np.pi*abs(amp)**2)


def tables():
    wave, two, po = defaultdict(dict), defaultdict(dict), defaultdict(dict)
    for r in read("wave.csv"):
        wave[key(r)][int(r["triangles"]), r["method"]] = float(r["level_dBsm"])
    for r in read("double.csv"):
        two[key(r)][int(r["strips_per_face"])] = level(r)
    for r in read("rays.csv"):
        po[key(r)][int(r["n"]), int(r["flip"]), r["solver"]] = (level(r, "double_"), level(r))
    assert len(po) == len(wave) == len(two) == 168
    assert all(len(v) == 16 for v in po.values())
    ref = {k: (two[k][16384], wave[k][2444, "EFIE"]) for k in wave}
    peak = {f: np.max([ref[k] for k in wave if k[2] == f], axis=0) for f in F}
    rows = []
    with (HERE / "comparison.csv").open("w", newline="") as fp:
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(["az_deg", "el_deg", "f_GHz", "pol", "n", "flip", "component",
                    "reference_dBsm", "below_peak_dB", "ref_spread_dB", "settled",
                    "stock_dBsm", "stock_error_dB", "patch_dBsm", "patch_error_dB",
                    "stock_F5_dBsm", "stock_F5_error_dB", "patch_F5_dBsm", "patch_F5_error_dB"])
        for k in wave:
            spread = (abs(two[k][16384]-two[k][4096]),
                      np.ptp([wave[k][n, method] for n in [1520, 2444] for method in ["EFIE", "CFIE"]]))
            for n in [44, 824]:
                for flip in [0, 1]:
                    for i, part in enumerate(["double", "total"]):
                        data = [*k, n, flip, part, ref[k][i], peak[k[2]][i] - ref[k][i], spread[i], int(spread[i] <= .5)]
                        for method in ["stock", "patch", "stock_F5", "patch_F5"]:
                            value = po[k][n, flip, method][i]
                            data.extend([value, value-ref[k][i]])
                        w.writerow(data)
                        rows.append(data)
    with (HERE / "depth.csv").open("w", newline="") as fp:
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(["n", "flip", "component", "f_GHz", "el_deg", "pol", "depth_bin_lower_dB",
                    "settled", "samples", "stock_over3", "patch_over3", "rescued", "lost",
                    "stock_F5_over3", "patch_F5_over3"])
        counts = defaultdict(lambda: np.zeros(7, int))
        for r in rows:
            a, e, f, pol, n, flip, part, ref0, depth, spread, settled = r[:11]
            misses = abs(np.array(r[12::2])) > 3
            counts[n, flip, part, f, e, pol, int(depth//10)*10, settled] += [
                1, misses[0], misses[1], misses[0] and not misses[1], misses[1] and not misses[0],
                misses[2], misses[3]]
        for k in sorted(counts):
            w.writerow([*k, *counts[k]])
    return rows


def graph(rows, part):
    fig, axes = plt.subplots(4, 4, figsize=(14, 9), sharex=True, sharey="row")
    for col, (f, e) in enumerate((f, e) for f in F for e in EL):
        axes[0, col].set_title(f"{f:g} GHz, elevation {e:g}°")
        for row, pol in [(0, "VV"), (2, "HH")]:
            ax, err = axes[row:row+2, col]
            g = [r for r in rows if r[1:4] == [e, f, pol] and r[6] == part]
            baseline = sorted(r for r in g if r[4:6] == [44, 0])
            assert [r[0] for r in baseline] == list(AZ)
            err.axhspan(-3, 3, color="#e3eeed")
            err.axhline(0, color="#aaa", lw=.6)
            ref = np.array([r[7] for r in baseline])
            unset = np.array([not r[10] for r in baseline])
            ax.plot(AZ, ref, lw=2, color="#222", label="Reference")
            for i, name, color in [(11, "Stock", "#a13d1a"), (13, "Trial", "#0675a1")]:
                for n, flip in [(824, 0), (824, 1), (44, 1), (44, 0)]:
                    d = sorted(r for r in g if r[4:6] == [n, flip])
                    y = np.array([r[i] for r in d])
                    primary = (n, flip) == (44, 0)
                    kw = dict(lw=1.6 if primary else .8, ls="-" if primary else ":",
                              alpha=1. if primary else .65, color=color)
                    ax.plot(AZ, y, label=name if primary else None, **kw)
                    err.plot(AZ, y - ref, **kw)
            if unset.any():
                ax.scatter(AZ[unset], ref[unset], facecolors="white", edgecolors="k", zorder=5, s=26)
            for tile in (ax, err):
                tile.grid(alpha=.2)
                tile.set_xlim(20, 70)
            if col == 0:
                ax.set_ylabel(pol+" level (dBsm)")
                err.set_ylabel(pol+" difference (dB)")
            if row == 2:
                err.set_xlabel("Azimuth (degrees)")
    title = "Two reflections against independent ray integration" if part == "double" else "Total against EFIE · open circles mark unsettled references"
    fig.suptitle(title, fontsize=15, y=.985)
    handles, labels = axes[0,0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(.5, .96))
    fig.subplots_adjust(left=.075, right=.99, top=.88, bottom=.07, wspace=.08, hspace=.12)
    fig.savefig(HERE / (part + ".png"), dpi=125)
    plt.close(fig)


if __name__ == "__main__":
    data = tables()
    for component in ("double", "total"):
        graph(data, component)
