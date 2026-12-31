"""Report signed look-level differences and sensitivity, including deep nulls."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from check import db, mie
from exterior_cases import center
from exterior_modes import amp, data, replacements
from exterior_poles import width
from outgoing import z
from report import save
from traces import az, wave

path = Path("data/exterior")


def read(key):
    return np.loadtxt(path / (key + ".tmp"))


def ghost(key):
    return np.loadtxt(path / ("ghost_" + key + ".txt"))


def old(case, frequency, run):
    with open("data/deep/probe_cuts.csv") as file:
        y = np.array(
            [
                float(r["test_dBsm"])
                for r in csv.DictReader(file)
                if r["body"] == case
                and abs(float(r["GHz"]) * 1000 - frequency) < 1e-5
                and r["run"] == run
            ]
        )
    assert len(y) == 362
    return y


def results():
    out = {}
    ref = ghost("disk10")
    u = abs(ref - ghost("disk6"))
    for key in ["0.12", "0.12 quadrature", "0.12 rim", "0.085", "0.066", "0.066 rim"]:
        out["Disk", 1.5, "RWG " + key] = read("rwg_" + key), ref, u
    assert np.max(abs(read("rwg_0.12") - old("disk", 1500, "0"))) < 0.0001
    out["Disk", 1.5, "Interior points"] = old("disk", 1500, "0.01"), ref, u
    for key in ["rim0", "rim2", "rim4", "disk", "rim6", "area", "no_axial", "denser"]:
        out["Disk", 1.5, key] = read(key), ref, u
    for mhz, label, coarse, fine in [(1495, "lower", 4, 6), (1505, "upper", 16, 24)]:
        g = ghost(f"disk{mhz}_{fine}")
        unc = abs(g - ghost(f"disk{mhz}_{coarse}"))
        out["Disk", mhz / 1000, label] = read(label), g, unc
    fs = center / 1000
    r = 0.44 * center / 1500
    lam = wave * 1500 / center
    exact = db(mie(r, z) * lam**2)
    change = abs(exact - db(mie(r, z, 52) * lam**2))
    for label, y in [
        ("RWG", old("sphere", center, "0")),
        ("Interior points", old("sphere", center, "0.01")),
        ("rings", read("sphere")),
        ("3D", read("3D")),
    ]:
        out["Sphere Mie", fs, label] = y, exact, change
    for n in [48, 96, 192, 384]:
        out["Sphere Mie", fs, "GHOST " + str(n)] = ghost("peak" + str(n)), exact, change
    out["Sphere GHOST", fs, "rings"] = (
        read("sphere"),
        ghost("peak384"),
        abs(ghost("peak384") - ghost("peak192")),
    )
    save("exterior/cuts", out)
    with open(path / "summary.csv", "w") as file:
        wr = csv.writer(file, lineterminator="\n")
        wr.writerow(
            [
                "body",
                "GHz",
                "test",
                "looks",
                "misses",
                "weak_looks",
                "weak_misses",
                "max_abs_dB",
                "max_ref_change_dB",
                "worst_az",
                "worst_pol",
                "worst_test",
                "worst_ref",
                "worst_diff",
                "depth",
                "ref_change_at_worst",
            ]
        )
        for (name, f, label), (y, r, u) in out.items():
            r, u = np.broadcast_arrays(r + np.zeros_like(y), u)
            i = np.argmax(abs(y - r))
            miss = abs(y - r) > 3
            weak = r < r.max() - 20
            wr.writerow(
                [
                    name,
                    f,
                    label,
                    len(y),
                    sum(miss),
                    sum(weak),
                    sum(miss & weak),
                    max(abs(y - r)),
                    max(u),
                    i // 2,
                    ("HH", "VV")[i % 2],
                    y[i],
                    r[i],
                    y[i] - r[i],
                    r.max() - r[i],
                    u[i],
                ]
            )
    print("Disk refined vs default", np.max(abs(read("denser") - read("disk"))))
    band = data("band")
    print(
        "Sphere sweep",
        len(band),
        sum(int(r["miss"]) for r in band),
        max(abs(float(r["diff_dB"])) for r in band),
    )
    return out


blue = "#00727b"
red = "#b33f26"
purple = "#675298"
ink = "#202a3a"


def decorate(ax):
    for a in np.ravel(ax):
        a.grid(alpha=0.17)
        a.spines[["top", "right"]].set_visible(False)
        a.tick_params(labelsize=9)


def plots(out):
    fs = center / 1000
    specs = [
        ("Disk", 1.5, ["RWG 0.12", "disk"], "GHOST 10×", "Disk, 1.500 GHz"),
        ("Sphere Mie", fs, ["RWG", "rings"], "Mie", "Sphere, 1.438670 GHz"),
        ("Disk", 1.495, ["lower"], "GHOST 6×", "Disk, 1.495 GHz"),
        ("Disk", 1.505, ["upper"], "GHOST 24×", "Disk, 1.505 GHz"),
    ]
    for index, name in [(0, "cuts"), (2, "flanks")]:
        fig, ax = plt.subplots(
            2, 4, figsize=(15, 5.8), layout="constrained", sharex=True
        )
        for j, (body, f, keys, legend, title) in enumerate(specs[index : index + 2]):
            for p, pol in enumerate(["HH", "VV"]):
                a, b = ax[:, j * 2 + p]
                a.set_title(title + "  " + pol, fontsize=11)
                b.axhspan(-3, 3, color=blue, alpha=0.08)
                for i, key in enumerate(keys):
                    y, r, u = out[body, f, key]
                    y, r, u = [x[p::2] for x in np.broadcast_arrays(y, r, u)]
                    if i == 0:
                        a.plot(az, r, color=ink, lw=2.5, label=legend)
                        b.fill_between(az, -u, u, color=ink, alpha=0.14)
                    base = key.startswith("RWG")
                    opt = {
                        "lw": 1.35,
                        "ls": "-" if base else "--",
                        "color": red if base else blue,
                    }
                    a.plot(az, y, label="RWG" if base else "Rings", **opt)
                    b.plot(az, y - r, **opt)
                b.set(
                    xlim=(0, 180),
                    xticks=[0, 45, 90, 135, 180],
                    xlabel="Azimuth (degrees)",
                )
                a.legend(fontsize=8, loc="best")
        ax[0, 0].set_ylabel("RCS (dBsm)")
        ax[1, 0].set_ylabel("Test minus reference (dB)")
        decorate(ax)
        fig.savefig(path / (name + ".png"), dpi=138)
        plt.close(fig)
    fig, ax = plt.subplots(2, 2, figsize=(11.5, 7.5), layout="constrained")
    a, b, c, d = ax.ravel()
    x = np.genfromtxt(path / "profile.csv", delimiter=",", skip_header=1)
    a.plot(x[:, 0] - center, x[:, 1], color=ink, lw=2, label="Mie")
    a.plot(
        x[:, 0] - center,
        x[:, 2],
        color=purple,
        lw=1.5,
        ls="--",
        label="Mie with TE6 omitted",
    )
    p = data("band")
    rows = [r for r in p if r["az_deg"] == "90" and r["pol"] == "VV"]
    a.scatter(
        [float(r["MHz"]) - center for r in rows],
        [float(r["rings_dBsm"]) for r in rows],
        facecolors="white",
        edgecolors=blue,
        s=25,
        linewidth=1.3,
        zorder=5,
        label="Rings",
    )
    _, l, h = width()
    a.axvspan(l - center, h - center, color=blue, alpha=0.09)
    a.set(
        xlabel="Offset from 1438.669572 MHz (MHz)",
        ylabel="RCS (dBsm)",
        title="Sphere at 90° VV",
    )
    a.legend(fontsize=8)
    for n, color in zip([720, 1280, 2000], [red, purple, blue]):
        vals = [float(r["imag_ohm"]) for r in data("poles") if int(r["triangles"]) == n]
        b.scatter(
            vals, [str(n)] * len(vals), s=60, marker="|", color=color, linewidths=2
        )
    b.axvspan(
        188.36515 - 0.06411,
        188.36515 + 0.06411,
        color=blue,
        alpha=0.12,
        label="One impedance half-width each way",
    )
    b.axvline(188.36515, color=ink, lw=1.3)
    b.set(
        xlabel="Imaginary part of pole impedance (ohms)",
        ylabel="Flat triangles",
        title="Sphere at fixed frequency, 13 poles per mesh",
        ylim=(-0.5, 2.9),
    )
    b.legend(fontsize=8, loc="upper left")
    for m, pol, axes in [(1, "VV", c), (4, "HH", d)]:
        for method, col in [("RWG", red), ("rings", blue)]:
            rows = [
                (float(r["MHz"]), amp(r))
                for r in data("disk_scan")
                if r["m"] == str(m) and r["pol"] == pol and r["method"] == method
            ]
            f, y = zip(*sorted(rows))
            axes.plot(
                f,
                np.abs(y),
                ".-",
                color=col,
                label="Rings" if method == "rings" else method,
            )
        axes.axvline(1500, lw=1, ls="--", color=ink)
        axes.set(
            xlabel="Frequency (MHz)",
            ylabel="Far amplitude magnitude (λ)",
            title=f"Disk at 90° {pol}, harmonic pair ±{m}",
        )
        axes.legend(fontsize=8)
    decorate(ax)
    fig.savefig(path / "mechanism.png", dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    replacements()
    out = results()
    plots(out)
