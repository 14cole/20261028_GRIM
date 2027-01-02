"""Five azimuth sections from the same unrounded powers used for scoring."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from score import HERE, NAMES, POL, db, files, power

INK, PO, G = "#202d3e", "#c64b20", "#007d88"
TITLES = (
    "Finned rocket",
    "Four canards",
    "Straight wings and tail",
    "Mid wings and tail fins",
    "Seven fins  /  held out",
)


def figure(name, title, powers):
    fig, ax = plt.subplots(
        2, 2, figsize=(13.5, 6.7), sharex=True, sharey="row", gridspec_kw={"height_ratios": [1.25, 1]}
    )
    fig.subplots_adjust(left=0.073, right=0.98, bottom=0.11, top=0.82, hspace=0.14, wspace=0.065)
    fig.text(0.073, 0.925, title, fontsize=19, weight="bold", color=INK)
    fig.text(0.073, 0.87, "6 GHz    /    Bare metal    /    Elevation 0°", color="#455d70", fontsize=12)
    x = np.arange(181)
    y = db(powers)[:, 0, :, :]
    hi = max(20, np.ceil(y.max() / 10) * 10)
    lo = min(-50, np.floor(y.min() / 10) * 10)
    for i, pol in enumerate(POL):
        top, bottom = ax[:, i]
        top.set_title(pol, fontsize=13, loc="left", weight="bold", color=INK)
        top.set_ylim(lo, hi)
        top.axhspan(lo, -40, color="#eff2f5")
        top.axhline(-40, linewidth=0.8, ls="--", color="#6b7a88")
        bottom.axhspan(-3, 3, color="#d9efdf")
        bottom.axhline(0, linewidth=0.6, color="#527365")
        bottom.set_xlabel("Azimuth from nose (degrees)")
        bottom.set_yticks([-20, -10, -3, 3, 10, 20])
        bottom.set_ylim(-25, 25)
        for a in (top, bottom):
            a.set_xlim(0, 180)
            a.set_xticks(np.arange(0, 181, 30))
            a.spines[["top", "right"]].set_visible(False)
            a.spines[["left", "bottom"]].set_color("#bac6d1")
            a.grid(color="#d3dce3", lw=0.55, alpha=0.75)
            a.tick_params(colors="#34495e", length=2)
        for j, (color, label) in enumerate([(INK, "Full wave"), (PO, "PO"), (G, "PO + GHOST")]):
            top.plot(x, y[j, :, i], color=color, lw=2.1 if j == 0 else 1.25, alpha=0.88, label=label)
            if j:
                error = np.where(y[0, :, i] >= -40, y[j, :, i] - y[0, :, i], np.nan)
                bottom.plot(x, np.clip(error, -25, 25), color=color, lw=1.22, marker=".", ms=1.9)
                for s, marker in [(1, "^"), (-1, "v")]:
                    far = (s * error) > 25
                    bottom.plot(
                        x[far], s * np.full(far.sum(), 24), marker, ms=5, color=color, clip_on=False
                    )
    ax[0, 0].set_ylabel("Level (dBsm)")
    ax[1, 0].set_ylabel("Error (dB)")
    fig.legend(
        *ax[0, 0].get_legend_handles_labels(),
        ncol=3,
        frameon=False,
        loc="upper right",
        bbox_to_anchor=(0.985, 0.984),
        fontsize=12,
    )
    fig.text(
        0.98,
        0.87,
        "Error = estimate − full wave     /     Green band ±3 dB",
        ha="right",
        fontsize=11,
        color="#455d70",
    )
    return fig


if __name__ == "__main__":
    for name, title in zip(NAMES, TITLES):
        fig = figure(name, title, [power(p) for p in files(name, 6, "bare")])
        fig.savefig(HERE / f"{name}.png", dpi=136)
        plt.close(fig)
