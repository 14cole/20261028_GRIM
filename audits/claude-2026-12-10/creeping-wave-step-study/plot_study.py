"""Plots for the creeping-wave step study.   python plot_study.py
Step signature = coherent difference (stepped cylinder) - (clean cylinder) at the look angle. The step is in the
shadow, so the difference is carried by waves that travelled around the surface.
Writes into <OUTPUT_DIR>/plots:
  step_signature_vs_frequency.png        each coating against frequency
  ranking.png / ranking.csv              band-averaged step signature of each coating relative to PEC (dB)
  map_<name>_<f>GHz.png                  one plot per map per frequency; markers are your coatings
  map_<name>.csv                         every grid value at every plotted frequency
  known_coatings_by_frequency.csv        each coating's properties, surface impedance and solved value per frequency
  impedance_map_check.csv                solved drawn coating vs what the impedance map predicts at its Zs"""
import sys, os, csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import study_config as C
from build_geometry import material_at, surface_impedance
POLS = ("VV", "HH")
LABELS = dict(eps_real="Re(eps)", eps_imag="electric loss, -Im(eps)", mu_real="Re(mu)", mu_imag="magnetic loss, -Im(mu)",
              resistance_ohm="surface resistance (ohms)", reactance_ohm="surface reactance (ohms)")


def shown(key, value):
    """Axis value as displayed: loss axes show the positive loss."""
    return -value if key.endswith("_imag") else value


def load(out, name):
    p = out / "cases" / (name + ".npz")
    if not p.exists():
        return None
    with np.load(p) as d:
        return {k: d[k] for k in d.files}


def condition(out, name):
    import json
    p = out / "cases" / (name + ".json")
    return (json.loads(p.read_text()).get("condition_est_max") or 0.0) if p.exists() else 0.0


def coating_point(m, coating, f):
    """(x, y, comparable) of a known coating on map m at frequency f. comparable = it shares everything the map holds fixed."""
    eps, mu = material_at(coating, f, HERE)
    if m["kind"] == "impedance":
        z = surface_impedance(coating, f, HERE)
        vals = dict(resistance_ohm=z.real, reactance_ohm=z.imag); same = True
    else:
        vals = dict(eps_real=eps.real, eps_imag=eps.imag, mu_real=mu.real, mu_imag=mu.imag)
        same = abs(coating["thickness_in"] - m["thickness_in"]) < 1e-9 and all(
            abs(vals[k] - v) <= 0.05 * max(abs(v), 1.0) for k, v in m.get("fixed", {}).items())
        if "eps_real" not in dict([m["x"], m["y"]]) and "eps_real" not in m.get("fixed", {}):
            same = same and abs(eps.real - 1) < 0.05
    return shown(m["x"][0], vals[m["x"][0]]), shown(m["y"][0], vals[m["y"][0]]), same


def to_index(v, axis):
    """Position of value v on a non-uniform axis drawn at integer positions (clamped to the map edge)."""
    order = np.argsort(axis); a = np.asarray(axis)[order]
    return float(np.interp(min(max(v, a[0]), a[-1]), a, np.asarray(order, float))), bool(a[0] <= v <= a[-1])


def main():
    out = (HERE / os.environ.get("STUDY_OUTPUT_DIR", C.OUTPUT_DIR)).resolve(); plots = out / "plots"; plots.mkdir(parents=True, exist_ok=True)
    pec = load(out, "pec")
    if pec is None:
        raise SystemExit("Run run_study.py first (the PEC pair is the baseline).")
    F = pec["frequencies_ghz"]
    named = {n: d for n, d in ((n, load(out, n)) for n in C.COATINGS) if d is not None}

    def level(d, pol, sel, mode=None):
        num = np.mean(np.abs(d["step_" + pol][sel] - d["clean_" + pol][sel]) ** 2)
        den = (np.mean(np.abs(pec["step_" + pol][sel] - pec["clean_" + pol][sel]) ** 2) if (mode or C.MAP_COLOR) == "relative_to_pec"
               else np.mean(np.abs(pec["clean_" + pol][sel]) ** 2))
        return float(10 * np.log10(num / den))
    everything = np.ones(len(F), bool)

    # 1. step signature vs frequency
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
    for ax, pol in zip(axes, POLS):
        ref = np.abs(pec["clean_" + pol])
        for n, d in [("pec", pec)] + list(named.items()):
            ax.plot(F, 20 * np.log10(np.abs(d["step_" + pol] - d["clean_" + pol]) / ref), label=n, lw=2.4 if n == "pec" else 1.4, color="k" if n == "pec" else None)
        ax.set_title(f"Step signature, {pol}"); ax.set_xlabel("frequency (GHz)"); ax.grid(alpha=0.3)
    axes[0].set_ylabel("|stepped - clean| relative to bare PEC cylinder return (dB)"); axes[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(plots / "step_signature_vs_frequency.png", dpi=150); plt.close(fig)

    # 2. ranking (band average)
    if named:
        rows = sorted(((n, level(d, "VV", everything, "relative_to_pec"), level(d, "HH", everything, "relative_to_pec")) for n, d in named.items()), key=lambda r: r[1])
        fig, ax = plt.subplots(figsize=(8, 0.5 * len(rows) + 1.8)); y = np.arange(len(rows))
        ax.barh(y, [r[1] for r in rows], color=["#2a7" if r[1] < 0 else "#c44" for r in rows])
        ax.set_yticks(y, [r[0] for r in rows]); ax.axvline(0, color="k", lw=1); ax.grid(axis="x", alpha=0.3)
        ax.set_xlabel("VV step signature relative to PEC, band average (dB)   negative = less surface wave")
        fig.tight_layout(); fig.savefig(plots / "ranking.png", dpi=150); plt.close(fig)
        with open(plots / "ranking.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["coating", "VV_vs_pec_db", "HH_vs_pec_db"]); w.writerows([(n, f"{a:.2f}", f"{b:.2f}") for n, a, b in rows])

    # 3. maps, one plot per frequency
    known, check = [], []
    label = ("step signature relative to PEC step signature (dB)" if C.MAP_COLOR == "relative_to_pec" else "step signature relative to bare PEC cylinder return (dB)")
    for name, m in C.MAPS.items():
        (xk, xs), (yk, ys) = m["x"], m["y"]
        cells = {(i, j): load(out, f"{name}_x{i}_y{j}") for i in range(len(xs)) for j in range(len(ys))}
        if not any(v is not None for v in cells.values()):
            continue
        ax_x, ax_y = [shown(xk, v) for v in xs], [shown(yk, v) for v in ys]
        flagged = [(i, j) for (i, j), d in cells.items() if d is not None and condition(out, f"{name}_x{i}_y{j}") > 1e6]
        table = []
        for f0 in C.MAP_PLOT_FREQUENCIES_GHZ:
            k = int(np.argmin(np.abs(F - f0))); sel = np.abs(F - F[k]) <= max(C.MAP_SMOOTH_GHZ, 1e-9)
            g = {pol: np.array([[level(cells[(i, j)], pol, sel) if cells[(i, j)] is not None else np.nan for i in range(len(xs))] for j in range(len(ys))]) for pol in POLS}
            for i in range(len(xs)):
                for j in range(len(ys)):
                    table.append([f"{F[k]:g}", xs[i], ys[j], f"{g['VV'][j, i]:.2f}", f"{g['HH'][j, i]:.2f}"])
            pts = []
            for n, d in named.items():
                px, py, same = coating_point(m, C.COATINGS[n], float(F[k]))
                (ix, inx), (iy, iny) = to_index(px, ax_x), to_index(py, ax_y)
                val = {pol: level(d, pol, sel) for pol in POLS}
                pts.append((n, ix, iy, same, inx and iny, val))
                if m["kind"] == "impedance":            # what the map predicts at this coating's surface impedance (bilinear)
                    pred = {}
                    for pol in POLS:
                        i0, j0 = min(int(ix), len(xs) - 2), min(int(iy), len(ys) - 2); tx, ty = ix - i0, iy - j0; G = g[pol]
                        pred[pol] = (G[j0, i0] * (1 - tx) * (1 - ty) + G[j0, i0 + 1] * tx * (1 - ty) + G[j0 + 1, i0] * (1 - tx) * ty + G[j0 + 1, i0 + 1] * tx * ty)
                    check.append([f"{F[k]:g}", n, C.COATINGS[n]["thickness_in"], f"{px:.1f}", f"{py:.1f}", "yes" if (inx and iny) else "no (clamped)",
                                  f"{val['VV']:.2f}", f"{pred['VV']:.2f}", f"{pred['VV'] - val['VV']:.2f}"])
            fig, axes = plt.subplots(1, 2, figsize=(14, 5.8))
            for ax, pol in zip(axes, POLS):
                vals = [v for v in g[pol].ravel() if np.isfinite(v)] + [q[5][pol] for q in pts]
                if C.MAP_COLOR == "relative_to_pec":
                    lim = max(3.0, float(np.max(np.abs(vals)))); kw = dict(cmap="RdBu_r", vmin=-lim, vmax=lim)
                else:
                    kw = dict(cmap="viridis", vmin=float(np.min(vals)), vmax=float(np.max(vals)))
                im = ax.imshow(g[pol], origin="lower", aspect="auto", **kw)
                ax.set_xticks(range(len(xs)), [f"{v + 0.0:g}" for v in ax_x]); ax.set_yticks(range(len(ys)), [f"{v + 0.0:g}" for v in ax_y])
                ax.set_xlabel(LABELS[xk]); ax.set_ylabel(LABELS[yk]); seen = {}
                for (i, j) in flagged:                      # solved above GHOST's usual conditioning limit
                    ax.plot([i - 0.38], [j - 0.36], marker="^", ms=5, color="k", mfc="none")
                for n, ix, iy, same, inside, val in pts:
                    key = (round(ix, 1), round(iy, 1)); dup = seen.get(key, 0); seen[key] = dup + 1
                    ax.scatter([ix + 0.2 * dup], [iy + 0.2 * dup], c=[val[pol]], s=150, marker="o" if same else "D", edgecolors="k" if inside else "0.45",
                               linewidths=1.6, zorder=3, **kw)
                    ax.annotate(f"{n} ({val[pol]:.1f})" + ("" if inside else " off map"), (ix + 0.2 * dup, iy + 0.2 * dup), textcoords="offset points", xytext=(8, 6),
                                fontsize=8, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.75))
                ax.set_title(f"{pol}, {F[k]:g} GHz"); fig.colorbar(im, ax=ax, label=label)
            if m["kind"] == "impedance":
                note = (f"Surface-impedance map (impedance surface on the outer contour of a {m['thickness_in']} in coating). Each coating sits at its equivalent "
                        "surface impedance for this frequency and is filled with its own solved drawn-coating value: matching colours mean the map predicts it.")
            else:
                fixed = ", ".join(f"{LABELS[a].split(',')[0]} {b:g}" for a, b in m.get("fixed", {}).items())
                note = (f"Drawn coating {m['thickness_in']} in thick; held fixed: {fixed}. Markers are filled with each coating's own solved value. "
                        "Circle = shares the fixed values and thickness; diamond = differs, so read its colour, not its background.")
            if flagged:
                note += "  Small triangle = solved above GHOST's usual conditioning limit (1e6); see QUALITY_GATE."
            fig.suptitle(note, fontsize=8.5, wrap=True); fig.tight_layout(rect=(0, 0, 1, 0.95))
            fig.savefig(plots / f"map_{name}_{F[k]:g}GHz.png", dpi=150); plt.close(fig)
        with open(plots / f"map_{name}.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["frequency_ghz", xk, yk, "VV_db", "HH_db"]); w.writerows(table)
    for f0 in C.MAP_PLOT_FREQUENCIES_GHZ:
        k = int(np.argmin(np.abs(F - f0))); sel = np.abs(F - F[k]) <= max(C.MAP_SMOOTH_GHZ, 1e-9)
        for n, d in named.items():
            eps, mu = material_at(C.COATINGS[n], float(F[k]), HERE); z = surface_impedance(C.COATINGS[n], float(F[k]), HERE)
            known.append([f"{F[k]:g}", n, C.COATINGS[n]["thickness_in"], f"{eps.real:.3g}", f"{eps.imag:.3g}", f"{mu.real:.3g}", f"{mu.imag:.3g}",
                          f"{z.real:.1f}", f"{z.imag:.1f}", f"{level(d, 'VV', sel):.2f}", f"{level(d, 'HH', sel):.2f}"])
    with open(plots / "known_coatings_by_frequency.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["frequency_ghz", "coating", "thickness_in", "eps_real", "eps_imag", "mu_real", "mu_imag", "Zs_resistance_ohm", "Zs_reactance_ohm", "VV_db", "HH_db"]); w.writerows(known)
    if check:
        with open(plots / "impedance_map_check.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["frequency_ghz", "coating", "thickness_in", "Zs_resistance_ohm", "Zs_reactance_ohm", "inside_map", "VV_drawn_db", "VV_map_prediction_db", "prediction_minus_drawn_db"]); w.writerows(check)
    print("Wrote", plots)


if __name__ == "__main__":
    main()
