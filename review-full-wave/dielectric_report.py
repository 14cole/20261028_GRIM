"""Tabulate all looks on equal terms. Test minus reference in dB."""

from contextlib import ExitStack
import gzip
import io
import csv
import numpy as np
from matplotlib import pyplot as plt
from check import mie, db, eta, c0
from dielectric_ref import folder, grid, az, impedance


def reference(body, f):
    if body == "disk":
        a, b = [np.loadtxt(folder / f"ghost_{f}_{n}.txt") for n in (40, 60)]
        return b, abs(a - b)
    f = float(f)
    z = 0.01 / eta + 0.5j if body == "stress" else np.conj(impedance(f)) / eta
    a, b = [db(mie(0.44 * f / 1500, z, n) * (c0 / (f * 1e6)) ** 2) for n in (36, 52)]
    return np.full(362, b), np.full(362, abs(a - b))


def sources():
    for body in ("sphere", "disk"):
        for f in grid:
            side, edge, count, *levels = np.loadtxt(folder / f"{body}_{f}.txt")
            yield body, f, "build", int(count), edge, np.array(levels), None
    for path in sorted(folder.glob("trial_*.npz")):
        _, body, group, f = path.stem.split("_")
        if group == "stress":
            body = "stress"
        with (
            path.with_name(path.name.replace("trial_", "info_"))
            .with_suffix(".csv")
            .open() as h
        ):
            row = next(csv.reader(h))
        with np.load(path) as dat:
            for tag in dat:
                dp = (
                    dat[tag.replace("gram64", "svd128").replace("64", "128")]
                    if "64" in tag
                    else None
                )
                yield (
                    body,
                    f,
                    group + "-" + tag,
                    int(row[3]),
                    float(row[4]),
                    dat[tag],
                    dp,
                )
    for path in sorted(folder.glob("ctrl_*.npz")):
        _, name, f = path.stem.split("_")
        body, group = name.split("-")
        with np.load(path) as dat:
            yield (
                body,
                f,
                "UPD-" + group,
                int(dat["count"]),
                float(dat["edge"]),
                dat["single"],
                dat["dp"] if dat["compared"] else None,
            )


def tables():
    scores = {}
    with ExitStack() as stack:

        def writer(name, head):
            if name.endswith(".gz"):
                stream = stack.enter_context(
                    gzip.GzipFile(
                        filename=str(folder / name), mode="wb", mtime=0, compresslevel=5
                    )
                )
                file = stack.enter_context(io.TextIOWrapper(stream))
            else:
                file = stack.enter_context((folder / name).open("w"))
            out = csv.writer(file, lineterminator="\n")
            out.writerow(head.split())
            return out

        header = "body MHz run az_deg el_deg pol test_dBsm reference_dBsm signed_dB below_peak_dB ref_change_dB miss"
        cuts = writer("looks.csv", header)
        diag = writer(
            "controls.csv.gz", header + " double_solve_dBsm single_minus_double_dB"
        )
        score = writer(
            "scores.csv",
            "body MHz run R_ohm X_ohm triangles longest_lambda looks miss weak weak_miss borderline max_ref_change_dB az_deg el_deg pol test_dBsm reference_dBsm signed_dB below_peak_dB ref_change_dB max_LU_or_SVD_difference_dB",
        )
        info = writer(
            "probes.csv",
            "body group MHz triangles longest_lambda cond1_est weight_scale method max_relative_held_out_E relative_QR_check",
        )
        for path in sorted(folder.glob("info_*.csv")):
            with path.open() as handle:
                info.writerows(csv.reader(handle))
        for body, f, tag, count, edge, y, dp in sources():
            ref, u = reference(body, f)
            assert np.isfinite([y, ref, u]).all()
            z = 0.01 - 0.5j * eta if body == "stress" else impedance(float(f))
            d = y - ref
            depth = ref.max() - ref
            weak = depth > 20
            miss = abs(d) > 3
            borderline = abs(abs(d) - 3) <= u
            i = np.argmax(abs(d))
            lu = "" if dp is None else max(abs(y - dp))
            angles = lambda j: [j // 2, 0, ("HH", "VV")[j % 2]]
            score.writerow(
                [
                    body,
                    f,
                    tag,
                    z.real,
                    z.imag,
                    count,
                    edge,
                    len(y),
                    miss.sum(),
                    weak.sum(),
                    (miss & weak).sum(),
                    borderline.sum(),
                    max(u),
                    *angles(i),
                    y[i],
                    ref[i],
                    d[i],
                    depth[i],
                    u[i],
                    lu,
                ]
            )
            for j in range(len(y)):
                row = [
                    body,
                    f,
                    tag,
                    *angles(j),
                    *[f"{x[j]:.9f}" for x in (y, ref, d, depth, u)],
                    int(miss[j]),
                ]
                if tag == "build":
                    cuts.writerow(row)
                else:
                    diag.writerow(
                        row
                        + (
                            ["", ""]
                            if dp is None
                            else [f"{dp[j]:.9f}", f"{y[j] - dp[j]:.9f}"]
                        )
                    )
            scores[body, float(f), tag] = (y, ref, u)
        check = writer(
            "ghost_refinement.csv", "MHz az_deg el_deg pol n40_dBsm n60_dBsm n90_dBsm"
        )
        for f in [1325, 1350, 1450]:
            a, b, c = [np.loadtxt(folder / f"ghost_{f}_{n}.txt") for n in [40, 60, 90]]
            for j in range(362):
                check.writerow([f, *angles(j), a[j], b[j], c[j]])
    return scores


def validate(scores):
    for body in ("sphere", "disk"):
        for f in grid:
            for tag in [
                "build",
                "fixed-raw128",
                "fixed-svd64_0.01",
                "fixed-svd128_0.01",
            ]:
                assert (body, f, tag) in scores
        for b, f, tag in scores:
            if b == body and tag == "UPD-default":
                # One vs two BLAS threads change single-precision pivoting and sums.
                assert max(abs(scores[b, f, tag][0] - scores[b, f, "build"][0])) < 0.02
    for body, f, tag, n in [
        ("disk", 1500, "fixed-raw128", 6),
        ("stress", 1500, "stress-raw128", 226),
        ("stress", 1500, "UPD-equal", 222),
        ("stress", 1500, "UPD-default", 0),
    ]:
        y, ref, u = scores[body, f, tag]
        assert (abs(y - ref) > 3).sum() == n


def panel(s, ax, body, f, pol, runs, title):
    a, b = ax
    sl = slice(pol, None, 2)
    ref = s[body, f, runs[0][0]][1][sl]
    a.plot(az, ref, label="GHOST" if body == "disk" else "Mie", lw=2.7, c="#222b3c")
    for (tag, label), color in zip(runs, ["#b43824", "#007e84", "#77529e"]):
        y = s[body, f, tag][0][sl]
        a.plot(az, y, label=label, c=color, lw=1.45)
        b.plot(az, y - ref, c=color, lw=1.4)
    a.set_title(title, loc="left", weight="bold", fontsize=11)
    a.legend(
        frameon=False,
        fontsize=8,
        loc="lower center" if body == "stress" else "best",
        ncols=2 if body == "stress" else 1,
    )
    if body == "stress":
        a.set_ylim(bottom=-29)
    if max(abs(x.get_ydata()).max() for x in b.lines) > 1.5:
        for sign in (-1, 1):
            b.axhline(sign * 3, lw=1, c="#ac7a00", ls="--")
    b.axhline(0, color="#323e56", lw=0.6)
    a.set_ylabel("Level (dBsm)")
    b.set_ylabel("Signed error (dB)")
    b.set_xlabel("Azimuth (degrees)")
    for axis in ax:
        axis.set_xticks(np.arange(0, 181, 30))
        axis.set_xlim(0, 180)
        axis.grid(alpha=0.2)
        axis.ticklabel_format(axis="y", style="plain", useOffset=False)


def plots(s):
    plt.rcParams.update(
        {
            "font.size": 9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.dpi": 145,
        }
    )
    fig, axes = plt.subplots(2, 2, figsize=(12, 6.2), layout="constrained")
    for col, body in enumerate(["sphere", "disk"]):
        for tag, label, color in [
            ("fixed-raw128", "Fixed RWG", "#84518b"),
            ("fixed-svd64_0.01", "Fixed RWG + mixed SVD", "#b54b12"),
            ("build", "UPD-275", "#007e84"),
        ]:
            err = np.array([abs(s[body, f, tag][0] - s[body, f, tag][1]) for f in grid])
            for ax, v in zip(axes[:, col], [err.max(axis=1), (err > 3).sum(axis=1)]):
                ax.plot(grid / 1000, v, ".-", lw=1.3, ms=5, c=color, label=label)
                ax.grid(alpha=0.22)
        axes[0, col].set_title(
            ["Sphere against Mie", "Sharp disk against GHOST"][col],
            loc="left",
            weight="bold",
        )
        axes[0, col].set_ylabel("Worst absolute difference (dB)")
        axes[0, col].legend(frameon=False, loc="center" if col == 0 else "upper right")
        axes[1, col].set_xlabel("Frequency (GHz)")
        axes[1, col].set_ylabel("Misses out of 362")
        axes[1, col].set_ylim(bottom=-0.6, top=max(1, axes[1, col].get_ylim()[1]))
        if col == 0:
            axes[1, col].set_yticks([0, 1])
            axes[1, col].text(
                1.5,
                0.55,
                "All three runs stayed within 3 dB",
                ha="center",
                color="#36475b",
            )
    fig.savefig(folder / "band.png")
    plt.close(fig)

    def cuts(name, columns):
        fig, axes = plt.subplots(
            2,
            len(columns),
            figsize=(6 * len(columns), 5.5),
            layout="constrained",
            height_ratios=(1.25, 1),
        )
        for ax, args in zip(axes.T, columns):
            panel(s, ax, *args)
        fig.savefig(folder / name)
        plt.close(fig)

    cuts(
        "cuts.png",
        [
            (
                "disk",
                1450,
                0,
                [("build", "UPD-275"), ("UPD-0.46", "Finer mesh")],
                "Sharp disk  ·  1.450 GHz  ·  HH",
            ),
            (
                "disk",
                1500,
                0,
                [("fixed-raw128", "442 triangles"), ("build", "UPD-275")],
                "Sharp disk  ·  1.500 GHz  ·  HH",
            ),
        ],
    )
    cuts(
        "sphere.png",
        [
            (
                "sphere",
                1500,
                1,
                [("build", "UPD-275")],
                "CSV sphere  ·  1.500 GHz  ·  VV",
            ),
            (
                "stress",
                1500,
                1,
                [
                    ("UPD-equal", "Equal impedances"),
                    ("UPD-default", "Interior damping"),
                    ("stress-svd64_0.01", "Mixed SVD"),
                ],
                "Stress sphere  ·  1.500 GHz  ·  VV",
            ),
        ],
    )


if __name__ == "__main__":
    s = tables()
    validate(s)
    plots(s)
