"""Regenerate B2 follow-up figures from saved solver outputs."""

import csv
from pathlib import Path
import numpy as np
from matplotlib import pyplot as plt
from traces import Z0
from poles import analytic

root = Path("data/deep")
navy, red, green = "#192940", "#b93c2d", "#007968"


def read(file):
    with open(root / (file + ".csv")) as fp:
        return list(csv.DictReader(fp))


def chart():
    series = read("probe_cuts")
    fig, axes = plt.subplots(2, 3, figsize=(14, 6), layout="constrained")
    for col, (name, title) in enumerate(
        [
            ("sphere", "Sphere  ·  Mie"),
            ("prolate", "Prolate spheroid  ·  GHOST"),
            ("disk", "Sharp disk  ·  GHOST"),
        ]
    ):
        a, b = axes[:, col]
        for tag, color, lab in [
            ("0", red, "Original"),
            ("0.01", green, "Interior points"),
        ]:
            data = [
                r
                for r in series
                if r["body"] == name
                and r["GHz"] == "1.5"
                and r["pol"] == "VV"
                and r["run"] == tag
            ]
            assert len(data) == 181
            x = np.arange(181)
            if tag == "0":
                a.plot(
                    x,
                    [float(r["ref_dBsm"]) for r in data],
                    label="Reference",
                    lw=2.6,
                    color=navy,
                )
            a.plot(
                x,
                [float(r["test_dBsm"]) for r in data],
                label=lab,
                color=color,
                lw=1.3,
                ls="--" if tag != "0" else "-",
            )
            b.plot(x, [float(r["diff_dB"]) for r in data], color=color, lw=1.3)
        a.set_title(title)
        if col == 0:
            a.legend(fontsize=9)
        if col != 1:
            b.axhspan(-3, 3, color=green, alpha=0.07)
        b.set_xlabel("Azimuth (degrees)")
        for g in (a, b):
            g.set_xlim(0, 180)
            g.set_xticks(np.arange(0, 181, 30))
            g.grid(alpha=0.2)
    axes[0, 0].set_ylabel("Monostatic RCS (dBsm)")
    axes[1, 0].set_ylabel("Test minus reference (dB)")
    fig.suptitle(
        "Fixed coating impedance at 1.5 GHz   /   VV   /   0° elevation", fontsize=15
    )
    fig.savefig(root / "comparison.png", dpi=150)
    plt.close(fig)


def diagnostic():
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.3), layout="constrained")
    data = sorted(
        [x for x in read("sweep") if x["case"] == "equal" and float(x["MHz"]) >= 1490],
        key=lambda x: float(x["MHz"]),
    )
    other = sorted(
        [x for x in read("probe_sweep") if float(x["MHz"]) >= 1490],
        key=lambda x: float(x["MHz"]),
    )
    for rows, key, color, label in [
        (data, "Mie_dBsm", navy, "Mie"),
        (data, "test_dBsm", red, "Original"),
        (other, "probe_dBsm", green, "40 interior points"),
    ]:
        a.plot(
            [float(r["MHz"]) - 1500 for r in rows],
            [float(r[key]) for r in rows],
            ".-" if color != green else ".--",
            color=color,
            label=label,
            lw=2.8 if color == navy else 1.3,
        )
    a.set_title("13° azimuth   /   0° elevation   /   VV")
    a.set_xlabel("Offset from 1.5 GHz (MHz)")
    a.set_ylabel("Sphere RCS (dBsm)")
    a.legend(fontsize=9)
    poles = read("poles")
    for m in [5, 6, 7, 8]:
        v = [
            float(x["imag_ohm"])
            for x in poles
            if int(x["m"]) == m
            and x["quadrature"] == "0"
            and float(x["relative_pencil_residual"]) < 1e-8
        ]
        assert len(v) == 11
        b.plot(
            [20 * m * m] * 11,
            v,
            "o",
            color=navy,
            ms=4,
            label="Discrete TE degree 5" if m == 5 else None,
        )
    b.axhline(Z0.imag, color=red, label="Coating reactance")
    b.axhline(
        analytic(5)[0].imag * 376.730313668,
        color=green,
        ls="--",
        label="Exact internal pole",
    )
    b.set_xticks([500, 720, 980, 1280])
    b.set_ylim(184, 196)
    b.legend(fontsize=9, loc="upper left", ncol=2)
    b.set_title("Pole migration at 1.5 GHz")
    b.set_xlabel("Triangles on the sphere")
    b.set_ylabel("Imaginary part of impedance (ohms)")
    for ax in [a, b]:
        ax.grid(alpha=0.2)
    fig.savefig(root / "diagnosis.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    chart()
    diagnostic()
