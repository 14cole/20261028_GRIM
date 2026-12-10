"""Plots and a metrics table from the datasets written by run_study.py.   python plot_study.py
Writes into <OUTPUT_DIR>/plots:
  <shape>_angle_cut.png      RCS vs look angle at PLOT_FREQUENCY_GHZ, all materials, VV and HH
  <shape>_delta_vs_<base>.png  same cut as change from the baseline (dB; negative = lower return)
  <shape>_range_<angle>.png  range profile (return strength vs down-range position) from the frequency sweep
  <shape>_delta_map_<material>.png  change from baseline over the whole frequency x angle grid (VV)
  metrics.csv                one row per shape/material/polarization with summary numbers"""
import sys, csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import study_config as C
C0_IN_PER_NS = 11.802852677            # speed of light, inches per nanosecond
POLS = ("VV", "HH")


def load(out):
    data = {}
    for shape in C.SHAPES:
        for name in C.MATERIALS:
            p = out / f"{shape}__{name}.npz"
            if p.exists():
                with np.load(p) as d:
                    data[(shape, name)] = {k: d[k] for k in d.files}
    return data


def power_mean_db(db):
    return 10 * np.log10(np.mean(10 ** (np.asarray(db) / 10)))


def range_profile(freqs, amp):
    """Hann-windowed inverse FFT of the complex sweep at one angle -> (down-range inches, dB re peak-capable scale)."""
    f = np.asarray(freqs); df = float(np.mean(np.diff(f)))
    if not np.allclose(np.diff(f), df, rtol=1e-6):
        return None
    n = 8 * len(f); w = np.hanning(len(f))
    # The stored amplitude carries a 1/sqrt(k) factor; remove it so every frequency has equal weight.
    prof = np.fft.fftshift(np.fft.ifft(amp * np.sqrt(f) * w, n)) / np.mean(w)
    rng = np.fft.fftshift(np.fft.fftfreq(n, d=df)) * C0_IN_PER_NS / 2.0       # two-way delay -> down-range, inches
    # Sign: with GHOST's exp(+jk.r) incident convention, positive values are farther from the radar.
    return rng, 20 * np.log10(np.abs(prof) + 1e-30)


def main():
    import os
    out = (HERE / os.environ.get("STUDY_OUTPUT_DIR", C.OUTPUT_DIR)).resolve(); plots = out / "plots"; plots.mkdir(parents=True, exist_ok=True)
    data = load(out)
    if not data:
        raise SystemExit("No datasets found. Run run_study.py first.")
    metrics = []
    for shape in C.SHAPES:
        names = [n for n in C.MATERIALS if (shape, n) in data]
        if not names:
            continue
        base = data.get((shape, C.BASELINE))
        any_d = data[(shape, names[0])]; F, A = any_d["frequencies_ghz"], any_d["angles_deg"]
        fi = int(np.argmin(np.abs(F - C.PLOT_FREQUENCY_GHZ)))
        # 1. angle cut
        fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
        for ax, pol in zip(axes, POLS):
            for n in names:
                ax.plot(A, data[(shape, n)][pol + "_db"][fi], label=n, lw=2.2 if n == C.BASELINE else 1.3, color="k" if n == C.BASELINE else None)
            ax.set_title(f"{shape}, {pol}, {F[fi]:g} GHz"); ax.set_xlabel("look angle (deg)   180 = nose-on for the teardrop"); ax.grid(alpha=0.3)
        axes[0].set_ylabel("2-D RCS (dB)"); axes[1].legend(fontsize=8)
        fig.tight_layout(); fig.savefig(plots / f"{shape}_angle_cut.png", dpi=150); plt.close(fig)
        if base is None:
            print(f"{shape}: baseline '{C.BASELINE}' not solved; skipping comparisons"); continue
        # 2. delta vs baseline
        fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
        for ax, pol in zip(axes, POLS):
            for n in names:
                if n != C.BASELINE:
                    ax.plot(A, data[(shape, n)][pol + "_db"][fi] - base[pol + "_db"][fi], label=n, lw=1.3)
            ax.axhline(0, color="k", lw=1); ax.set_title(f"{shape}, {pol}, {F[fi]:g} GHz: change from {C.BASELINE}")
            ax.set_xlabel("look angle (deg)"); ax.grid(alpha=0.3)
        axes[0].set_ylabel("dB relative to baseline (negative = lower return)"); axes[1].legend(fontsize=8)
        fig.tight_layout(); fig.savefig(plots / f"{shape}_delta_vs_{C.BASELINE}.png", dpi=150); plt.close(fig)
        # 3. range profiles
        for angle in C.RANGE_PROFILE_ANGLES_DEG:
            ai = int(np.argmin(np.abs(A - angle)))
            fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True); drew = False
            for ax, pol in zip(axes, POLS):
                for n in names:
                    rp = range_profile(F, data[(shape, n)][pol][:, ai])
                    if rp is None:
                        continue
                    drew = True
                    ax.plot(rp[0], rp[1], label=n, lw=2.2 if n == C.BASELINE else 1.3, color="k" if n == C.BASELINE else None)
                ax.set_title(f"{shape}, {pol}, look angle {A[ai]:g} deg"); ax.set_xlabel("down-range position (in); later = farther from radar"); ax.grid(alpha=0.3)
            if drew:
                top = max(l.get_ydata().max() for ax in axes for l in ax.get_lines())
                axes[0].set_ylim(top - 60, top + 3); axes[0].set_ylabel("return (dB, common scale)"); axes[1].legend(fontsize=8)
                fig.tight_layout(); fig.savefig(plots / f"{shape}_range_{A[ai]:g}deg.png", dpi=150)
            plt.close(fig)
        # 4. frequency x angle maps of the change (VV)
        for n in names:
            if n == C.BASELINE or len(F) < 2:
                continue
            d = data[(shape, n)]["VV_db"] - base["VV_db"]; lim = max(3.0, float(np.percentile(np.abs(d), 98)))
            fig, ax = plt.subplots(figsize=(8, 4.6))
            im = ax.pcolormesh(A, F, d, cmap="RdBu_r", vmin=-lim, vmax=lim, shading="auto")
            fig.colorbar(im, label=f"VV change from {C.BASELINE} (dB)"); ax.set_xlabel("look angle (deg)"); ax.set_ylabel("frequency (GHz)")
            ax.set_title(f"{shape}: {n}"); fig.tight_layout(); fig.savefig(plots / f"{shape}_delta_map_{n}.png", dpi=150); plt.close(fig)
        # 5. metrics
        lo, hi = C.TRAVELLING_WAVE_SECTOR_DEG; sector = (A >= lo) & (A <= hi)
        for n in names:
            for pol in POLS:
                db = data[(shape, n)][pol + "_db"]; row = dict(shape=shape, material=n, pol=pol)
                row["mean_all_db"] = power_mean_db(db); row["change_mean_all_db"] = row["mean_all_db"] - power_mean_db(base[pol + "_db"])
                if shape == "teardrop" and sector.any():
                    row["tw_sector_peak_db_at_plot_freq"] = float(db[fi, sector].max())
                    row["tw_sector_peak_change_db"] = float(db[fi, sector].max() - base[pol + "_db"][fi, sector].max())
                    row["tw_sector_mean_change_db_all_freqs"] = power_mean_db(db[:, sector]) - power_mean_db(base[pol + "_db"][:, sector])
                if shape == "cylinder" and len(F) > 2:
                    # creeping-wave ripple: peak-to-peak of the backscatter vs frequency after removing its slow trend
                    cut = db[:, int(np.argmin(np.abs(A - 0.0)))]; trend = np.polyval(np.polyfit(F, cut, 2), F)
                    row["ripple_pk_pk_db"] = float(np.ptp(cut - trend))
                    bcut = base[pol + "_db"][:, int(np.argmin(np.abs(A - 0.0)))]
                    row["ripple_change_db"] = row["ripple_pk_pk_db"] - float(np.ptp(bcut - np.polyval(np.polyfit(F, bcut, 2), F)))
                metrics.append(row)
    keys = []
    for r in metrics:
        keys += [k for k in r if k not in keys]
    with open(plots / "metrics.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader()
        for r in metrics:
            w.writerow({k: (f"{v:.2f}" if isinstance(v, float) else v) for k, v in r.items()})
    print("Wrote plots and metrics.csv to", plots)


if __name__ == "__main__":
    main()
