"""Summarize exact-invariance checks for all F6 variants, including weak levels."""
from score import HERE, read, plt, np, defaultdict, csv

rows = list(read("moves.csv"))
assert len(rows) == 4*8*30
counts = defaultdict(lambda: np.zeros(3, int))
for r in rows:
    k = r["solver"], r["mode"], r["pol"], 10*int(float(r["base_depth_dB"]) // 10)
    counts[k] += [1, abs(float(r["change_dB"])) > 3, abs(float(r["sweep_minus_alone_dB"])) > 3]
with (HERE / "move_depth.csv").open("w", newline="") as fp:
    w = csv.writer(fp, lineterminator="\n")
    w.writerow(["solver", "mode", "pol", "base_depth_bin_lower_dB", "samples", "change_over3", "sweep_over3"])
    for k in sorted(counts):
        w.writerow([*k, *counts[k]])

for group in ["stock", "patch_F5"]:
    fig, axs = plt.subplots(4, 3, figsize=(12.5, 8.8), sharex=True, sharey="row")
    for i, f in enumerate([1, 5, 10]):
        axs[0,i].set_title(f"{f} GHz")
        for j, pol in enumerate(["VV", "HH"]):
            ax, err = axs[2*j:2*j+2, i]
            err.axhspan(-3, 3, color="#e3eeed")
            err.axhline(0, color="#aaa", lw=.6)
            for mode in dict.fromkeys(r["mode"] for r in rows):
                d = [r for r in rows if r["solver"] == group and r["mode"] == mode
                     and r["pol"] == pol and float(r["f_GHz"]) == f]
                x = [float(r["original_az_deg"]) for r in d]
                fmt = {"color":"black", "lw":2.6} if mode == "original" else {"lw":1.1}
                line, = ax.plot(x, [float(r["test_dBsm"]) for r in d], "-o", ms=2.5, label=mode, **fmt)
                if mode != "original":
                    err.plot(x, [float(r["change_dB"]) for r in d], "-o", ms=2.5, color=line.get_color())
            for tile in [ax, err]:
                tile.grid(alpha=.2)
                tile.set_xticks([20, 32.5, 45, 57.5, 70])
            if i == 0:
                ax.set_ylabel(pol + " level (dBsm)")
                err.set_ylabel(pol + " change (dB)")
            if j == 1:
                err.set_xlabel("Original azimuth (degrees)")
    name = "Stock PO" if group == "stock" else "Trial patch and F5"
    fig.suptitle(name + " · 20× corner, elevation 15°, same physical looks", y=.98)
    handles, labels = axs[0,0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=8, frameon=False, bbox_to_anchor=(.5, .96))
    fig.subplots_adjust(left=.08, right=.99, top=.87, bottom=.07, wspace=.08, hspace=.12)
    fig.savefig(HERE / ("moves_" + group + ".png"), dpi=120)
    plt.close(fig)
