"""Heat maps of the creeping-wave step signature from the files written by sweep_materials.py.
No command line: edit the settings below and run
    python plot_heatmaps.py

It reads every SUBTRACTED_DIR/er.._ei.._mr.._mi...csv, gets the material from the file name, and draws one
picture per frequency: two material parameters on the axes, colour = strength of (stepped - clean).
The two parameters that are not on the axes are held at the values in FIXED.
Optionally it marks existing materials on the map from GHOST material files.
"""
import csv, re
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent

# ------------------------------------------------------------------ settings
SUBTRACTED_DIR = HERE / "sweep_output" / "subtracted"
PLOT_DIR = HERE / "sweep_output" / "heatmaps"

X_AXIS = "mu_real"                     # any two of: eps_real, eps_imag, mu_real, mu_imag
Y_AXIS = "mu_imag"
FIXED = {"eps_real": 15.0, "eps_imag": -1.0}     # the two parameters that are not on the axes

FREQUENCIES_GHZ = None                 # None = every frequency in the files, or a list such as [6.0, 10.0]
POLARIZATIONS = ["VV", "HH"]           # VV carries the creeping wave; HH is the control

COLOR = "relative_to_pec"              # "relative_to_pec": dB relative to the bare-metal step signature (needs pec.csv)
#                                        "absolute":        20*log10|stepped - clean| in GHOST 2-D RCS dB
COLOR_LIMITS = None                    # None = automatic, or (low, high) in dB to keep all pictures on one scale
CONTOUR_STEP_DB = None                  # None = no lines, or e.g. 10 to draw a contour line every 10 dB

# Existing materials to mark.  label: GHOST material file (frequency_hz,eps_real,eps_imag,mu_real,mu_imag),
# or label: (eps_real, eps_imag, mu_real, mu_imag) for a constant material.  {} = no points.
MATERIALS = {
    "example magram": HERE.parent / "materials" / "example_magram.csv",
    "example constant": (15.0, -1.0, 2.0, -1.5),
}
FIXED_TOLERANCE = 0.05                 # a material within 5 % of FIXED counts as "on this map"
# ---------------------------------------------------------------------------

KEYS = ("eps_real", "eps_imag", "mu_real", "mu_imag")
LABELS = {"eps_real": "Re(eps)", "eps_imag": "Im(eps)  (negative = loss)",
          "mu_real": "Re(mu)", "mu_imag": "Im(mu)  (negative = loss)"}
NAME = re.compile(r"^er(-?[\d.]+)_ei(-?[\d.]+)_mr(-?[\d.]+)_mi(-?[\d.]+)$")


def read_result(path):
    """{frequency: {"VV": complex, "HH": complex}}"""
    out = {}
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            out[round(float(row["frequency_ghz"]), 6)] = {
                pol: complex(float(row[pol + "_real"]), float(row[pol + "_imag"])) for pol in ("VV", "HH")}
    return out


def read_material(spec, frequency_ghz):
    """Material values at one frequency: constants, or a GHOST material file interpolated in frequency."""
    if not isinstance(spec, (str, Path)):
        return dict(zip(KEYS, (float(v) for v in spec)))
    with open(spec, newline="") as handle:
        rows = sorted((float(r["frequency_hz"]), [float(r[k]) for k in KEYS]) for r in csv.DictReader(handle))
    f = np.array([r[0] for r in rows]); table = np.array([r[1] for r in rows])
    return {k: float(np.interp(frequency_ghz * 1e9, f, table[:, i])) for i, k in enumerate(KEYS)}


def edges(v):
    """Cell edges for cell centres v (one value -> a cell of width 1)."""
    v = np.asarray(v, float)
    if len(v) == 1:
        return np.array([v[0] - 0.5, v[0] + 0.5])
    mid = (v[:-1] + v[1:]) / 2
    return np.concatenate([[v[0] - (mid[0] - v[0])], mid, [v[-1] + (v[-1] - mid[-1])]])


def main():
    if X_AXIS == Y_AXIS or X_AXIS not in KEYS or Y_AXIS not in KEYS:
        raise SystemExit("X_AXIS and Y_AXIS must be two different names out of " + ", ".join(KEYS))
    held = [k for k in KEYS if k not in (X_AXIS, Y_AXIS)]
    missing = [k for k in held if k not in FIXED]
    if missing:
        raise SystemExit("FIXED must give a value for " + " and ".join(missing))

    cases = []                                             # (material dict, result)
    for path in sorted(Path(SUBTRACTED_DIR).glob("*.csv")):
        m = NAME.match(path.stem)
        if not m:
            continue
        material = dict(zip(KEYS, (float(g) for g in m.groups())))
        if all(abs(material[k] - FIXED[k]) < 1e-6 for k in held):
            cases.append((material, read_result(path)))
    if not cases:
        raise SystemExit(f"No files in {SUBTRACTED_DIR} with " + ", ".join(f"{k} = {FIXED[k]:g}" for k in held))

    pec = None
    if COLOR == "relative_to_pec":
        pec_path = Path(SUBTRACTED_DIR) / "pec.csv"
        if not pec_path.exists():
            raise SystemExit('COLOR = "relative_to_pec" needs subtracted/pec.csv; run the PEC pair or use "absolute".')
        pec = read_result(pec_path)

    xs = sorted({c[0][X_AXIS] for c in cases}); ys = sorted({c[0][Y_AXIS] for c in cases})
    frequencies = sorted(cases[0][1]) if FREQUENCIES_GHZ is None else [round(float(f), 6) for f in FREQUENCIES_GHZ]
    Path(PLOT_DIR).mkdir(parents=True, exist_ok=True)
    unit = "step signature relative to bare metal (dB)" if pec else "step signature, |stepped - clean| (dB)"
    table = [["frequency_ghz", "polarization", X_AXIS, Y_AXIS, "value_db"]]
    points = [["frequency_ghz", "material", *KEYS, "on_this_map", *[p + "_map_value_db" for p in POLARIZATIONS]]]

    for f in frequencies:
        fig, axes = plt.subplots(1, len(POLARIZATIONS), figsize=(6.6 * len(POLARIZATIONS), 5.4), squeeze=False)
        point_rows = {}
        for ax, pol in zip(axes[0], POLARIZATIONS):
            grid = np.full((len(ys), len(xs)), np.nan)
            for material, result in cases:
                if f not in result:
                    continue
                value = 20 * np.log10(max(abs(result[f][pol]), 1e-300))
                if pec:
                    value -= 20 * np.log10(max(abs(pec[f][pol]), 1e-300))
                grid[ys.index(material[Y_AXIS]), xs.index(material[X_AXIS])] = value
                table.append([f"{f:g}", pol, material[X_AXIS], material[Y_AXIS], f"{value:.3f}"])
            if COLOR_LIMITS:
                lo, hi = COLOR_LIMITS
            elif pec:
                hi = max(3.0, float(np.nanmax(np.abs(grid)))); lo = -hi
            else:
                lo, hi = float(np.nanmin(grid)), float(np.nanmax(grid))
            mesh = ax.pcolormesh(edges(xs), edges(ys), np.ma.masked_invalid(grid),
                                 cmap="RdBu_r" if pec else "viridis", vmin=lo, vmax=hi)
            fig.colorbar(mesh, ax=ax, label=unit)
            for label, spec in MATERIALS.items():
                m = read_material(spec, f)
                on_map = all(abs(m[k] - FIXED[k]) <= FIXED_TOLERANCE * max(abs(FIXED[k]), 1.0) for k in held)
                inside = xs[0] <= m[X_AXIS] <= xs[-1] and ys[0] <= m[Y_AXIS] <= ys[-1]
                value = ""
                if inside and len(xs) > 1 and len(ys) > 1:           # bilinear from the four cells around the point
                    i = min(int(np.searchsorted(xs, m[X_AXIS], side="right")) - 1, len(xs) - 2)
                    j = min(int(np.searchsorted(ys, m[Y_AXIS], side="right")) - 1, len(ys) - 2)
                    u = (m[X_AXIS] - xs[i]) / (xs[i + 1] - xs[i]); v = (m[Y_AXIS] - ys[j]) / (ys[j + 1] - ys[j])
                    estimate = ((1 - u) * (1 - v) * grid[j, i] + u * (1 - v) * grid[j, i + 1]
                                + (1 - u) * v * grid[j + 1, i] + u * v * grid[j + 1, i + 1])
                    value = "" if np.isnan(estimate) else f"{estimate:.2f}"
                px = min(max(m[X_AXIS], edges(xs)[0]), edges(xs)[-1]); py = min(max(m[Y_AXIS], edges(ys)[0]), edges(ys)[-1])
                ax.plot(px, py, "o" if on_map else "D", ms=9, mfc="black" if on_map else "white", mec="black", mew=1.6)
                note = "" if inside else " (off map)"
                ax.annotate(label + note, (px, py), xytext=(8, 6), textcoords="offset points", fontsize=8,
                            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.8))
                point_rows.setdefault(label, [f"{f:g}", label, *[f"{m[k]:.4g}" for k in KEYS],
                                              "yes" if on_map else "no"]).append(value)
            if CONTOUR_STEP_DB and len(xs) > 2 and len(ys) > 2 and not np.isnan(grid).all():
                levels = np.arange(np.floor(lo / CONTOUR_STEP_DB) * CONTOUR_STEP_DB, hi + CONTOUR_STEP_DB, CONTOUR_STEP_DB)
                lines = ax.contour(xs, ys, np.ma.masked_invalid(grid), levels=levels, colors="black", linewidths=0.6, alpha=0.6)
                ax.clabel(lines, fmt="%g", fontsize=7)
            ax.set_xticks(xs[::max(1, len(xs) // 10)]); ax.set_yticks(ys[::max(1, len(ys) // 10)])   # at most about 10 labels
            ax.set_xlabel(LABELS[X_AXIS]); ax.set_ylabel(LABELS[Y_AXIS]); ax.set_title(f"{pol}, {f:g} GHz")
        points.extend(point_rows.values())
        note = "Held fixed: " + ", ".join(f"{LABELS[k].split('  ')[0]} = {FIXED[k]:g}" for k in held)
        if MATERIALS:
            note += ".  Filled circle = material matches the fixed values; open diamond = it does not, so the colour under it is not its own."
        fig.suptitle(note, fontsize=8)
        fig.tight_layout(rect=(0, 0, 1, 0.95))
        fig.savefig(Path(PLOT_DIR) / f"heatmap_{X_AXIS}_vs_{Y_AXIS}_{f:g}GHz.png", dpi=150)
        plt.close(fig)

    for name, rows in (("heatmap_values.csv", table), ("material_points.csv", points)):
        with open(Path(PLOT_DIR) / name, "w", newline="") as handle:
            csv.writer(handle).writerows(rows)
    print(f"{len(frequencies)} pictures -> {PLOT_DIR}")


if __name__ == "__main__":
    main()
