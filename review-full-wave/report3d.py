"""Per-look comparisons. The finned-body rows explicitly lack a truth reference."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from report import save
from traces import az
from trial3d import archive, path, runs


def read(name):
    with np.load(archive(name)) as record:
        return record["y"]


def ghost(name):
    folder = path if name.startswith("hull") else Path("data/exterior")
    return np.loadtxt(folder / f"ghost_{name}.txt")


def rwg(h):
    return np.loadtxt(path / f"rwg{h}.txt")


def timings():
    with open(path / "timing.csv", "w") as file:
        out = csv.writer(file, lineterminator="\n")
        out.writerow(
            [
                "case",
                "rows",
                "columns",
                "QR_rank_or_minus1",
                "max_weighted_fit_relative_residual",
                "max_abs_coefficient",
                "solve_seconds",
                "peak_process_MiB",
            ]
        )
        for key in runs + [
            "disk1495",
            "disk1505",
            "refine1495",
            "refine1500",
            "refine1505",
        ]:
            with np.load(archive(key)) as rec:
                a = rec["stats"]
            out.writerow([key, *[int(v) for v in a[:3]], *a[3:]])


def comparisons():
    out = {}
    for body, f, keys, case, n1, n2 in [
        (
            "Disk",
            1.5,
            ["disk5_16", "fast5_16", "fast7_20", "refine1500"],
            "disk",
            6,
            10,
        ),
        ("Disk", 1.495, ["disk1495", "refine1495"], "disk1495_", 4, 6),
        ("Disk", 1.505, ["disk1505", "refine1505"], "disk1505_", 16, 24),
        ("Hull", 1.5, ["hull6_17", "hull7_18"], "hull", 24, 36),
    ]:
        r = ghost(case + str(n2))
        u = abs(r - ghost(case + str(n1)))
        for key in keys:
            out[body, f, key] = (read(key), r, u)
    save("coupled/ghost_cuts", out)
    alt = {
        "3D middle vs fine": (read("middle"), read("fine")),
        "3D coarse vs fine": (read("coarse"), read("fine")),
        "3D coarse vs middle": (read("coarse"), read("middle")),
        "RWG 0.24 vs 0.20": (rwg(0.24), rwg(0.2)),
        "RWG 0.30 vs 0.20": (rwg(0.3), rwg(0.2)),
        "3D fine vs RWG 0.20": (read("fine"), rwg(0.2)),
    }
    with open(path / "fin_pairs.csv", "w") as file:
        wr = csv.writer(file, lineterminator="\n")
        wr.writerow(
            [
                "pair",
                "GHz",
                "az_deg",
                "el_deg",
                "pol",
                "first_dBsm",
                "second_dBsm",
                "first_minus_second_dB",
                "below_second_peak_dB",
                "over_3dB",
                "independent_truth",
            ]
        )
        for label, (y, r) in alt.items():
            for j, a in enumerate(y):
                wr.writerow(
                    [
                        label,
                        1.5,
                        j // 2,
                        0,
                        ("HH", "VV")[j % 2],
                        a,
                        r[j],
                        a - r[j],
                        r.max() - r[j],
                        int(abs(a - r[j]) > 3),
                        "unavailable",
                    ]
                )
    with open(path / "summary.csv", "w") as file:
        wr = csv.writer(file, lineterminator="\n")
        wr.writerow(
            [
                "body",
                "GHz",
                "run_or_pair",
                "comparison",
                "looks",
                "over_3dB",
                "weak",
                "weak_over_3dB",
                "worst_az",
                "pol",
                "test_dBsm",
                "comparator_dBsm",
                "diff_dB",
                "depth_dB",
                "GHOST_change_at_worst_dB",
                "GHOST_max_change_dB",
                "over_6dB",
            ]
        )
        for (body, f, label), (y, r, u) in list(out.items()) + [
            (("Four fins", 1.5, k), (*v, None)) for k, v in alt.items()
        ]:
            diff = y - r
            i = np.argmax(abs(diff))
            weak = r < r.max() - 20
            miss = abs(diff) > 3
            entry = [
                body,
                f,
                label,
                "GHOST" if u is not None else "consistency only",
                len(y),
                sum(miss),
                sum(weak),
                sum(miss & weak),
                i // 2,
                ("HH", "VV")[i % 2],
                y[i],
                r[i],
                diff[i],
                r.max() - r[i],
                u[i] if u is not None else "",
                u.max() if u is not None else "",
                sum(abs(diff) > 6),
            ]
            wr.writerow(entry)
            print(label, entry[5:14])
    return out


ink = "#172840"
green = "#00827e"
red = "#be492e"
purple = "#694690"


def panels(name, specs, paired=False):
    fig, ax = plt.subplots(
        2, len(specs) * 2, figsize=(15.5, 6), layout="constrained", sharex=True
    )
    for j, (title, ref, label, lines) in enumerate(specs):
        for p, pol in enumerate(["HH", "VV"]):
            a, b = ax[:, 2 * j + p]
            r = ref[p::2]
            a.set_title(f"{title}  {pol}", fontsize=11)
            a.plot(az, r, color=ink, lw=2.4, label=label)
            b.axhspan(-3, 3, color=green, alpha=0.1)
            b.axhline(0, color=ink, alpha=0.3, lw=0.6)
            for y, key, col, ls in lines:
                a.plot(az, y[p::2], color=col, ls=ls, lw=1.3, label=key)
                b.plot(az, y[p::2] - r, color=col, ls=ls, lw=1.2)
            a.legend(fontsize=8, loc="best")
            b.set(
                xlim=(0, 180), xticks=[0, 45, 90, 135, 180], xlabel="Azimuth (degrees)"
            )
    for x in ax.ravel():
        x.grid(alpha=0.16)
        x.spines[["top", "right"]].set_visible(False)
        x.tick_params(labelsize=9)
    ax[0, 0].set_ylabel("Monostatic RCS (dBsm)")
    ax[1, 0].set_ylabel("Color minus black (dB)" if paired else "3D minus GHOST (dB)")
    fig.savefig(path / (name + ".png"), dpi=137)
    plt.close(fig)


def charts(o):
    panels(
        "reference",
        [
            (
                "Disk at 1.500 GHz",
                ghost("disk10"),
                "GHOST 10×",
                [
                    (read("disk5_16"), "3D order 5", red, "-"),
                    (read("refine1500"), "3D finer rim", green, "--"),
                ],
            ),
            (
                "Unfinned hull at 1.500 GHz",
                ghost("hull36"),
                "GHOST 36",
                [
                    (read("hull6_17"), "3D coarse", red, "-"),
                    (read("hull7_18"), "3D refined", green, "--"),
                ],
            ),
        ],
    )
    panels(
        "flanks",
        [
            (
                f"Disk at {f / 1000:.3f} GHz",
                o["Disk", f / 1000, "disk" + str(f)][1],
                f"GHOST {n}×",
                [(read("disk" + str(f)), "3D order 7", red, "-")]
                + [(read("refine" + str(f)), "3D finer rim", green, "--")],
            )
            for f, n in [(1495, 6), (1505, 24)]
        ],
    )
    panels(
        "four_fins",
        [
            (
                "Four fins, 1.500 GHz",
                read("fine"),
                "3D fine",
                [(read("middle"), "3D middle", green, "-")],
            ),
            (
                "Four fins, 1.500 GHz",
                rwg(0.2),
                "RWG 0.20",
                [(rwg(0.24), "RWG 0.24", red, "-")],
            ),
        ],
        True,
    )
    panels(
        "cross",
        [
            (
                "Four fins, 1.500 GHz",
                rwg(0.2),
                "RWG 0.20",
                [(read("fine"), "3D fine", purple, "-")],
            ),
            (
                "Four fins, 1.500 GHz",
                read("fine"),
                "3D fine",
                [(read("coarse"), "3D coarse", red, "-")],
            ),
        ],
        True,
    )


if __name__ == "__main__":
    timings()
    charts(comparisons())
