from check import *
import csv
import matplotlib.pyplot as plt


def save(name, results, azimuth=np.arange(181), el=0):
    az = np.repeat(azimuth, 2)
    el = np.broadcast_to(el, np.shape(azimuth)).repeat(2)
    pol = np.tile(["HH", "VV"], len(azimuth))
    with open(f"data/{name}.csv", "w") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(
            [
                "body",
                "GHz",
                "run",
                "az_deg",
                "el_deg",
                "pol",
                "test_dBsm",
                "ref_dBsm",
                "diff_dB",
                "below_peak_dB",
                "ref_change_dB",
                "miss",
            ]
        )
        for (body, freq, label), (y, r, u) in results.items():
            y, r, u = np.broadcast_arrays(y, r, u)
            assert len(y) == len(az) and np.all(np.isfinite([y, r, u]))
            peak = r.max()
            for a, b, c, d, e, h in zip(az, el, pol, y, r, u):
                wr.writerow(
                    [
                        body,
                        f"{freq:.10g}",
                        label,
                        a,
                        b,
                        c,
                        *[f"{v:.8f}" for v in (d, e, d - e, peak - e, h)],
                        int(abs(d - e) > 3),
                    ]
                )
            i = np.argmax(abs(y - r))
            weak = r < peak - 20
            ok = u <= 0.5
            miss = abs(y - r) > 3
            print(
                body,
                round(freq, 6),
                label,
                miss.sum(),
                (miss & weak).sum(),
                weak.sum(),
                (miss & ok).sum(),
                ok.sum(),
                az[i],
                pol[i],
                *(round(x, 4) for x in (y[i], r[i], y[i] - r[i], peak - r[i], u[i])),
            )


def plot(name, results, panels, x=np.arange(181)):
    fig, ax = plt.subplots(
        2,
        len(panels),
        figsize=(5 * len(panels), 6),
        squeeze=False,
        layout="constrained",
    )
    for j, (body, freq, p, labels) in enumerate(panels):
        a, b = ax[:, j]
        for i, label in enumerate(labels):
            y, r, u = results[body, freq, label]
            y, r, u = [np.broadcast_to(z, y.shape)[p::2] for z in [y, r, u]]
            if i == 0:
                a.plot(x, r, color="k", label="Reference", lw=2)
            a.plot(x, y, label=label, lw=1.2)
            b.plot(x, y - r, lw=1.2)
        a.set_title(f"{body}   {freq:.5g} GHz   " + ["HH", "VV"][p])
        a.legend(fontsize=8)
        if name in ("D2", "B6"):
            b.axhline(0, lw=0.8, color="k")
        else:
            b.axhspan(-3, 3, color="#aaaaaa", alpha=0.18)
        b.set_xlabel("Azimuth (degrees)")
        for z in [a, b]:
            z.set_xlim(x[0], x[-1])
            z.grid(alpha=0.25)
    ax[0, 0].set_ylabel("Monostatic RCS (dBsm)")
    ax[1, 0].set_ylabel("Test minus reference (dB)")
    fig.savefig("data/" + name + ".png", dpi=130)
    plt.close(fig)
