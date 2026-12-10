"""Plots for the creeping-wave step study.   python plot_study.py
The step signature is the coherent difference  D = (stepped cylinder) - (clean cylinder)  at the look angle.
Because the step is in the shadow, D is carried by waves that travelled around the surface.
Writes into <OUTPUT_DIR>/plots:
  step_signature_vs_frequency.png   |D| for each coating, relative to the bare PEC cylinder's own return (dB)
  ranking.png, ranking.csv          band-averaged step signature of each coating relative to PEC's (dB)
  material_map.png, material_map.csv  the same number over the MAP grid of electric and magnetic loss"""
import sys, os, csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import study_config as C
POLS = ("VV", "HH")


def load(out, name):
    p = out / "cases" / (name + ".npz")
    if not p.exists():
        return None
    with np.load(p) as d:
        return {k: d[k] for k in d.files}


def band_power(d, pol):
    """Band-averaged |D|^2 (mean over the frequency sweep)."""
    return float(np.mean(np.abs(d["step_" + pol] - d["clean_" + pol]) ** 2))


def main():
    out = (HERE / os.environ.get("STUDY_OUTPUT_DIR", C.OUTPUT_DIR)).resolve(); plots = out / "plots"; plots.mkdir(parents=True, exist_ok=True)
    pec = load(out, "pec")
    if pec is None:
        raise SystemExit("Run run_study.py first (the PEC pair is the baseline).")
    F = pec["frequencies_ghz"]
    named = {n: load(out, n) for n in C.COATINGS}; named = {n: d for n, d in named.items() if d is not None}
    rel = lambda d, pol: 10 * np.log10(band_power(d, pol) / band_power(pec, pol))

    # 1. step signature vs frequency
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
    for ax, pol in zip(axes, POLS):
        ref = np.abs(pec["clean_" + pol])
        for n, d in [("pec", pec)] + list(named.items()):
            ax.plot(F, 20 * np.log10(np.abs(d["step_" + pol] - d["clean_" + pol]) / ref), label=n,
                    lw=2.4 if n == "pec" else 1.4, color="k" if n == "pec" else None)
        ax.set_title(f"Step signature, {pol}"); ax.set_xlabel("frequency (GHz)"); ax.grid(alpha=0.3)
    axes[0].set_ylabel("|stepped - clean| relative to bare PEC cylinder return (dB)"); axes[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(plots / "step_signature_vs_frequency.png", dpi=150); plt.close(fig)

    # 2. ranking
    if named:
        rows = sorted(((n, rel(d, "VV"), rel(d, "HH")) for n, d in named.items()), key=lambda r: r[1])
        fig, ax = plt.subplots(figsize=(8, 0.5 * len(rows) + 1.8))
        y = np.arange(len(rows)); ax.barh(y, [r[1] for r in rows], color=["#2a7" if r[1] < 0 else "#c44" for r in rows])
        ax.set_yticks(y, [r[0] for r in rows]); ax.axvline(0, color="k", lw=1); ax.grid(axis="x", alpha=0.3)
        ax.set_xlabel("VV step signature relative to PEC (dB)   negative = less creeping wave reaches the step and returns")
        fig.tight_layout(); fig.savefig(plots / "ranking.png", dpi=150); plt.close(fig)
        with open(plots / "ranking.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["coating", "VV_step_signature_vs_pec_db", "HH_step_signature_vs_pec_db"])
            w.writerows([(n, f"{a:.2f}", f"{b:.2f}") for n, a, b in rows])

    # 3. material map
    m = C.MAP; E, U = m["eps_imag"], m["mu_imag"]
    grid = {pol: np.full((len(U), len(E)), np.nan) for pol in POLS}
    for i in range(len(E)):
        for j in range(len(U)):
            d = load(out, f"map_e{i}_m{j}")
            if d is not None:
                for pol in POLS:
                    grid[pol][j, i] = rel(d, pol)
    if np.isfinite(grid["VV"]).any():
        lim = max(3.0, float(np.nanmax(np.abs(grid["VV"]))))
        fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
        for ax, pol in zip(axes, POLS):
            im = ax.imshow(grid[pol], origin="lower", cmap="RdBu_r", vmin=-lim, vmax=lim, aspect="auto")
            ax.set_xticks(range(len(E)), [f"{-e:g}" for e in E]); ax.set_yticks(range(len(U)), [f"{-u:g}" for u in U])
            ax.set_xlabel("electric loss,  -Im(eps)"); ax.set_ylabel("magnetic loss,  -Im(mu)")
            for j in range(len(U)):
                for i in range(len(E)):
                    if np.isfinite(grid[pol][j, i]):
                        ax.text(i, j, f"{grid[pol][j, i]:.1f}", ha="center", va="center", fontsize=8)
            ax.set_title(f"{pol}: step signature relative to PEC (dB)")
            fig.colorbar(im, ax=ax)
        fig.suptitle(f"Coating {m['thickness_in']} in thick, Re(eps) = {m['eps_real']}, Re(mu) = {m['mu_real']}; "
                     f"cylinder radius {C.RADIUS_IN} in, step {C.STEP_HEIGHT_IN} in, {F[0]:g}-{F[-1]:g} GHz", fontsize=10)
        fig.tight_layout(); fig.savefig(plots / "material_map.png", dpi=150); plt.close(fig)
        with open(plots / "material_map.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["eps_imag", "mu_imag", "VV_step_signature_vs_pec_db", "HH_step_signature_vs_pec_db"])
            for i, e in enumerate(E):
                for j, u in enumerate(U):
                    w.writerow([e, u, f"{grid['VV'][j, i]:.2f}", f"{grid['HH'][j, i]:.2f}"])
    print("Wrote", plots)


if __name__ == "__main__":
    main()
