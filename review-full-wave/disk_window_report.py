"""Publish complete comparisons for the three ways to request the same frequency."""

import csv

import matplotlib.pyplot as plt
import numpy as np

from dielectric_ref import az, impedance
from disk_band_ref import band, folder

modes = ("extended", "local", "alone")
labels = ["Extended 1–2 GHz list", "1 MHz sweep only", "One frequency at a time"]
colors = ["#207689", "#b4392e", "#744bad"]


def reference():
    with (folder / "ghost.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    actual = [
        (int(r["MHz"]), int(r["az_deg"]), int(r["el_deg"]), r["pol"]) for r in rows
    ]
    expected = [(f, int(i), 0, p) for f in band for i in az for p in ["HH", "VV"]]
    if actual != expected:
        raise ValueError("GHOST reference incomplete or out of order")
    return tuple(
        np.array([float(r[f"n{n}_dBsm"]) for r in rows]).reshape(len(band), 362)
        for n in [40, 60]
    )


def tables():
    coarse, ref = reference()
    results = {}
    with (
        (folder / "looks.csv").open("w") as views,
        (folder / "scores.csv").open("w") as totals,
    ):
        cuts = csv.writer(views, lineterminator="\n")
        scores = csv.writer(totals, lineterminator="\n")
        cuts.writerow(
            [
                "MHz",
                "plan",
                "az_deg",
                "el_deg",
                "pol",
                "test_dBsm",
                "GHOST_dBsm",
                "signed_dB",
                "below_peak_dB",
                "ref_change_dB",
                "miss",
            ]
        )
        scores.writerow(
            [
                "MHz",
                "plan",
                "top_GHz",
                "R_ohm",
                "X_ohm",
                "triangles",
                "longest_lambda",
                "misses",
                "weak",
                "weak_miss",
                "ref_sensitive",
                "worst_az_deg",
                "el_deg",
                "pol",
                "test_dBsm",
                "GHOST_dBsm",
                "signed_dB",
                "below_peak_dB",
                "ref_change_dB",
            ]
        )
        for i, f in enumerate(band):
            r = ref[i]
            depth = max(r) - r
            u = abs(r - coarse[i])
            extra = ()
            if f == 1450:
                extra = tuple("fine_" + x for x in modes)
            if f in (1445, 1446):
                extra = ("fine_extended",)
            for tag in modes + extra:
                with np.load(folder / f"{tag}_{f}.npz") as a:
                    y = a["levels"]
                    z = complex(a["ohms"])
                    details = [
                        f,
                        tag,
                        a["top"],
                        z.real,
                        z.imag,
                        a["triangles"],
                        a["edge"],
                    ]
                np.testing.assert_allclose(z, impedance(f), rtol=1e-12)
                if y.shape != (362,) or not np.isfinite([y, r, u]).all():
                    raise ValueError("Invalid sample")
                results[tag, f] = y
                d = y - r
                miss = abs(d) > 3
                weak = depth > 20
                j = int(abs(d).argmax())

                def look(k, values=(y, r, d, depth, u)):
                    return [
                        k // 2,
                        0,
                        ("HH", "VV")[k % 2],
                        *[f"{v[k]:.9f}" for v in values],
                    ]

                scores.writerow(
                    details
                    + [
                        sum(miss),
                        sum(weak),
                        sum(miss & weak),
                        sum(abs(abs(d) - 3) <= u),
                        *look(j),
                    ]
                )
                for k in range(362):
                    cuts.writerow([f, tag, *look(k), int(miss[k])])
    with (folder / "precision.csv").open("w") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(
            [
                "MHz",
                "plan",
                "az_deg",
                "el_deg",
                "pol",
                "single_LU_dBsm",
                "double_LU_dBsm",
                "single_minus_double_dB",
            ]
        )
        for name in modes:
            with np.load(folder / f"lu_{name}.npz") as a:
                y, p = a["levels"], a["precise"]
            for j in range(362):
                w.writerow(
                    [
                        1450,
                        name,
                        j // 2,
                        0,
                        ("HH", "VV")[j % 2],
                        y[j],
                        p[j],
                        y[j] - p[j],
                    ]
                )
            print(name, "largest single LU change", max(abs(y - p)))
    return ref, results


def charts(ref, runs):
    plt.rcParams.update(
        {
            "font.size": 9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.dpi": 145,
        }
    )
    fig, axes = plt.subplots(2, 2, figsize=(12, 6.5), layout="constrained")
    i = band.index(1450)
    for col, tag in enumerate(["", "fine_"]):
        a, b = axes[:, col]
        a.set_title(
            ["Default triangles", "Target side reduced to 46%"][col]
            + "  ·  1.450 GHz HH",
            loc="left",
            weight="bold",
        )
        a.plot(az, ref[i, ::2], color="#172a40", lw=3, label="GHOST")
        for name, title, c in zip(modes, labels, colors):
            v = runs[tag + name, 1450][::2]
            a.plot(az, v, color=c, lw=1.4, label=title)
            b.plot(az, v - ref[i, ::2], color=c, lw=1.5)
        for h in [-3, 3]:
            b.axhline(h, lw=1, color="#9d7400", ls="--")
        b.axhline(0, lw=0.7, color="#354559")
        a.set_ylim(-99, 2)
        a.legend(frameon=False, ncols=2, loc="lower center", fontsize=8)
        a.set_ylabel("Level (dBsm)")
        b.set_ylabel("Test minus GHOST (dB)")
        b.set_xlabel("Azimuth (degrees)")
        for ax in (a, b):
            ax.set_xticks(np.arange(0, 181, 30))
            ax.set_xlim(0, 180)
            ax.grid(alpha=0.2)
    fig.savefig(folder / "azimuth.png")
    plt.close(fig)
    fig, axes = plt.subplots(2, 1, figsize=(9, 6.3), layout="constrained")
    j = 2 * 67
    a, b = axes
    a.plot(band, ref[:, j], lw=2.6, c="#172a40", label="GHOST")
    for tag, title, c in zip(modes, labels, colors):
        y = np.array([runs[tag, f] for f in band])
        e = abs(y - ref)
        a.plot(band, y[:, j], ".-", color=c, lw=1.3, label=title)
        b.plot(band, (e > 3).sum(axis=1), ".-", color=c, lw=1.3, label=title)
    a.scatter(
        [1445, 1446, 1450],
        [runs["fine_extended", f][j] for f in (1445, 1446, 1450)],
        s=35,
        color="#00874d",
        label="46% target side",
        marker="D",
        zorder=5,
    )
    a.set_title("Sharp disk  ·  67° HH  ·  0° elevation", loc="left", weight="bold")
    a.set_ylabel("Level (dBsm)")
    a.legend(frameon=False, fontsize=8, loc="best")
    b.set_xlabel("Frequency (MHz)")
    b.set_ylabel("Misses out of 362")
    b.set_title("Both polarizations  ·  0° to 180° azimuth", loc="left", weight="bold")
    b.set_ylim(-0.25, max(4.3, b.get_ylim()[1]))
    b.yaxis.get_major_locator().set_params(integer=True)
    for ax in axes:
        ax.set_xticks(np.arange(1440, 1461, 2))
        ax.set_xlim(1439.75, 1460.25)
        ax.grid(alpha=0.2)
    fig.savefig(folder / "window.png")
    plt.close(fig)


def agreement(ref, runs):
    # These are different discretizations of a common model. Retain all three.
    levels = np.array([[runs[tag, f] for f in band] for tag in modes])
    spread = np.ptp(levels, axis=0)
    off = abs(levels - ref) > 3
    common = (spread <= 2) & off.all(axis=0)
    with (folder / "agreement.csv").open("w") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(
            [
                "MHz",
                "az_deg",
                "el_deg",
                "pol",
                "extended_dBsm",
                "local_dBsm",
                "alone_dBsm",
                "range_dB",
                "GHOST_dBsm",
                "below_peak_dB",
            ]
        )
        for i, j in np.argwhere(common):
            w.writerow(
                [
                    band[i],
                    j // 2,
                    0,
                    ("HH", "VV")[j % 2],
                    *levels[:, i, j],
                    spread[i, j],
                    ref[i, j],
                    max(ref[i]) - ref[i, j],
                ]
            )
    print(
        "All three within 2 dB and all three miss",
        int(common.sum()),
        "of",
        int((spread <= 2).sum()),
        "in agreement",
    )
    for name, mask in zip(modes, off):
        print(name, int(mask.sum()), "misses of", ref.size)
    with (folder / "null_reference.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 724:
        raise ValueError("Incomplete GHOST null checks")
    for f in [1445, 1446]:
        for n in [90, 120]:
            v = np.array([float(r[f"n{n}_dBsm"]) for r in rows if int(r["MHz"]) == f])
            print(
                f,
                n,
                "elements per wavelength at 67 HH",
                v[134],
                "refined misses",
                sum(abs(runs["fine_extended", f] - v) > 3),
            )


if __name__ == "__main__":
    reference_levels, levels = tables()
    charts(reference_levels, levels)
    agreement(reference_levels, levels)
