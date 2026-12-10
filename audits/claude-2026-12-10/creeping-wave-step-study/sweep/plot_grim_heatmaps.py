"""Heat maps from a folder of coherently subtracted .grim files (see subtract_grim.py).
No command line: edit the settings below and run   python plot_grim_heatmaps.py

Each file name gives the material:  er<eps_real>_ei<eps_imag>_mr<mu_real>_mi<mu_imag>.grim
(or any name with exactly four numbers in that order, e.g. 15_-1_2_-1.5.grim). Loss is a negative
imaginary part. One picture per frequency: two material parameters on the axes, colour = strength of
the subtracted result at one angle. The two parameters not on the axes are held at FIXED.
If the folder has pec.grim (bare-metal subtraction) the colour can be shown relative to it.
"""
import csv, re, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent

# ------------------------------------------------------------------ settings
GRIM_ROOT = None                        # folder that contains GRIM_Backend; None = find it above this file
SUBTRACTED_DIR = r"C:\data\subtracted"
PLOT_DIR = r"C:\data\subtracted\heatmaps"

AZIMUTH_DEG = 0.0                       # the angle to read (nearest stored value is used)
ELEVATION_DEG = 0.0

X_AXIS = "mu_real"                      # any two of: eps_real, eps_imag, mu_real, mu_imag
Y_AXIS = "mu_imag"
FIXED = {"eps_real": 15.0, "eps_imag": -1.0}     # the two parameters that are not on the axes

FREQUENCIES_GHZ = None                  # None = every frequency in the files, or a list such as [6.0, 10.0]
POLARIZATIONS = ["VV", "HH"]            # VV carries the creeping wave; HH is the control

COLOR = "relative_to_pec"               # "relative_to_pec": dB relative to pec.grim in the same folder
#                                         "absolute":        the file's own dB unit (dBsm, dBke or dB)
COLOR_LIMITS = None                     # None = automatic, or (low, high) in dB for one scale on all pictures
CONTOUR_STEP_DB = None                  # None = no lines, or e.g. 10 to draw a contour line every 10 dB

# Existing materials to mark.  label: GHOST material file (frequency_hz,eps_real,eps_imag,mu_real,mu_imag),
# or label: (eps_real, eps_imag, mu_real, mu_imag) for a constant material.  {} = no points.
MATERIALS = {
    # "my magram": r"C:\data\materials\my_magram.csv",
    # "paint": (3.5, -0.05, 1.0, 0.0),
}
FIXED_TOLERANCE = 0.05                  # a material within 5 % of FIXED counts as "on this map"
# ---------------------------------------------------------------------------

KEYS = ("eps_real", "eps_imag", "mu_real", "mu_imag")
LABELS = {"eps_real": "Re(eps)", "eps_imag": "Im(eps)  (negative = loss)",
          "mu_real": "Re(mu)", "mu_imag": "Im(mu)  (negative = loss)"}
NUMBER = r"([-+]?\d+(?:\.\d+)?)"
NAMED = re.compile(rf"er{NUMBER}_ei{NUMBER}_mr{NUMBER}_mi{NUMBER}", re.IGNORECASE)


def find_grim():
    if GRIM_ROOT:
        return Path(GRIM_ROOT).expanduser().resolve()
    for parent in HERE.parents:
        if (parent / "GRIM_Backend").is_dir():
            return parent
    raise SystemExit("Set GRIM_ROOT at the top of this script to the folder that contains GRIM_Backend.")


def material_from_name(stem):
    """eps and mu from a file name, or None if the name does not hold them."""
    m = NAMED.search(stem)
    numbers = m.groups() if m else re.findall(rf"(?<![\d.]){NUMBER}(?![\d.])", stem)
    if len(numbers) != 4:
        return None
    return dict(zip(KEYS, (float(n) + 0.0 for n in numbers)))


def read_grim(path):
    """{frequency_ghz: {pol: (linear power, dB in the file's own unit)}} at the chosen angle, and the unit."""
    from GRIM_Backend.io.loaders import load_dataset
    d = load_dataset(str(path)).convert_axis_units(azimuth="deg", elevation="deg", frequency="GHz")
    az = int(np.argmin(np.abs(np.asarray(d.azimuths, float) - AZIMUTH_DEG)))
    el = int(np.argmin(np.abs(np.asarray(d.elevations, float) - ELEVATION_DEG)))
    pols = [str(p).upper() for p in d.polarizations.tolist()]
    out = {}
    for i, f in enumerate(np.asarray(d.frequencies, float)):
        out[round(float(f), 6)] = {}
        for pol in POLARIZATIONS:
            if pol.upper() not in pols:
                raise SystemExit(f"{Path(path).name} has no {pol} polarization (it has {', '.join(pols)}).")
            power = float(d.power[az, el, i, pols.index(pol.upper())])
            out[round(float(f), 6)][pol] = (power, float(d.linear_to_default_db(power, float(f), eps=0)) if power > 0 else -300.0)
    return out, d.default_log_unit()


def read_material(spec, frequency_ghz):
    if not isinstance(spec, (str, Path)):
        return dict(zip(KEYS, (float(v) for v in spec)))
    with open(spec, newline="") as handle:
        rows = sorted((float(r["frequency_hz"]), [float(r[k]) for k in KEYS]) for r in csv.DictReader(handle))
    f = np.array([r[0] for r in rows]); table = np.array([r[1] for r in rows])
    return {k: float(np.interp(frequency_ghz * 1e9, f, table[:, i])) for i, k in enumerate(KEYS)}


def edges(v):
    v = np.asarray(v, float)
    if len(v) == 1:
        return np.array([v[0] - 0.5, v[0] + 0.5])
    mid = (v[:-1] + v[1:]) / 2
    return np.concatenate([[v[0] - (mid[0] - v[0])], mid, [v[-1] + (v[-1] - mid[-1])]])


def main():
    sys.path.insert(0, str(find_grim()))
    if X_AXIS == Y_AXIS or X_AXIS not in KEYS or Y_AXIS not in KEYS:
        raise SystemExit("X_AXIS and Y_AXIS must be two different names out of " + ", ".join(KEYS))
    held = [k for k in KEYS if k not in (X_AXIS, Y_AXIS)]
    if any(k not in FIXED for k in held):
        raise SystemExit("FIXED must give a value for " + " and ".join(held))

    cases = []; skipped = []; unit = "dB"; pec = None
    for path in sorted(Path(SUBTRACTED_DIR).glob("*.grim")):
        if path.stem.lower() == "pec":
            continue
        material = material_from_name(path.stem)
        if material is None:
            skipped.append(path.name); continue
        if all(abs(material[k] - FIXED[k]) < 1e-6 for k in held):
            result, unit = read_grim(path)
            cases.append((material, result))
    if skipped:
        print("No eps/mu in these file names, skipped: " + ", ".join(skipped))
    if not cases:
        raise SystemExit(f"No .grim files in {SUBTRACTED_DIR} with " + ", ".join(f"{k} = {FIXED[k]:g}" for k in held))
    if COLOR == "relative_to_pec":
        pec_path = Path(SUBTRACTED_DIR) / "pec.grim"
        if not pec_path.exists():
            raise SystemExit('COLOR = "relative_to_pec" needs pec.grim in the folder; add it or use "absolute".')
        pec, _ = read_grim(pec_path)

    xs = sorted({c[0][X_AXIS] for c in cases}); ys = sorted({c[0][Y_AXIS] for c in cases})
    frequencies = sorted(cases[0][1]) if FREQUENCIES_GHZ is None else [round(float(f), 6) for f in FREQUENCIES_GHZ]
    Path(PLOT_DIR).mkdir(parents=True, exist_ok=True)
    label = "subtracted result relative to bare metal (dB)" if pec else f"subtracted result ({unit})"
    table = [["frequency_ghz", "polarization", X_AXIS, Y_AXIS, "value_db"]]

    for f in frequencies:
        if pec and f not in pec:
            raise SystemExit(f"pec.grim has no {f:g} GHz.")
        fig, axes = plt.subplots(1, len(POLARIZATIONS), figsize=(6.6 * len(POLARIZATIONS), 5.4), squeeze=False)
        for ax, pol in zip(axes[0], POLARIZATIONS):
            grid = np.full((len(ys), len(xs)), np.nan)
            for material, result in cases:
                if f not in result:
                    continue
                power, db = result[f][pol]
                value = 10 * np.log10(max(power, 1e-300) / max(pec[f][pol][0], 1e-300)) if pec else db
                grid[ys.index(material[Y_AXIS]), xs.index(material[X_AXIS])] = value
                table.append([f"{f:g}", pol, material[X_AXIS], material[Y_AXIS], f"{value:.3f}"])
            if np.isnan(grid).all():
                raise SystemExit(f"No file has {f:g} GHz.")
            if COLOR_LIMITS:
                lo, hi = COLOR_LIMITS
            elif pec:
                hi = max(3.0, float(np.nanmax(np.abs(grid)))); lo = -hi
            else:
                lo, hi = float(np.nanmin(grid)), float(np.nanmax(grid))
            mesh = ax.pcolormesh(edges(xs), edges(ys), np.ma.masked_invalid(grid),
                                 cmap="RdBu_r" if pec else "viridis", vmin=lo, vmax=hi)
            fig.colorbar(mesh, ax=ax, label=label)
            for name, spec in MATERIALS.items():
                m = read_material(spec, f)
                on_map = all(abs(m[k] - FIXED[k]) <= FIXED_TOLERANCE * max(abs(FIXED[k]), 1.0) for k in held)
                ex, ey = edges(xs), edges(ys)
                inside = ex[0] <= m[X_AXIS] <= ex[-1] and ey[0] <= m[Y_AXIS] <= ey[-1]
                px = min(max(m[X_AXIS], ex[0]), ex[-1]); py = min(max(m[Y_AXIS], ey[0]), ey[-1])
                ax.plot(px, py, "o" if on_map else "D", ms=9, mfc="black" if on_map else "white", mec="black", mew=1.6)
                ax.annotate(name + ("" if inside else " (off map)"), (px, py), xytext=(8, 6), textcoords="offset points",
                            fontsize=8, bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.8))
            if CONTOUR_STEP_DB and len(xs) > 2 and len(ys) > 2 and not np.isnan(grid).all():
                levels = np.arange(np.floor(lo / CONTOUR_STEP_DB) * CONTOUR_STEP_DB, hi + CONTOUR_STEP_DB, CONTOUR_STEP_DB)
                lines = ax.contour(xs, ys, np.ma.masked_invalid(grid), levels=levels, colors="black", linewidths=0.6, alpha=0.6)
                ax.clabel(lines, fmt="%g", fontsize=7)
            ax.set_xticks(xs[::max(1, len(xs) // 10)]); ax.set_yticks(ys[::max(1, len(ys) // 10)])   # at most about 10 labels
            ax.set_xlabel(LABELS[X_AXIS]); ax.set_ylabel(LABELS[Y_AXIS]); ax.set_title(f"{pol}, {f:g} GHz")
        note = "Held fixed: " + ", ".join(f"{LABELS[k].split('  ')[0]} = {FIXED[k]:g}" for k in held)
        if MATERIALS:
            note += ".  Filled circle = material matches the fixed values; open diamond = it does not, so the colour under it is not its own."
        fig.suptitle(note, fontsize=8)
        fig.tight_layout(rect=(0, 0, 1, 0.95))
        fig.savefig(Path(PLOT_DIR) / f"heatmap_{X_AXIS}_vs_{Y_AXIS}_{f:g}GHz.png", dpi=150)
        plt.close(fig)

    with open(Path(PLOT_DIR) / "heatmap_values.csv", "w", newline="") as handle:
        csv.writer(handle).writerows(table)
    print(f"{len(cases)} files, {len(frequencies)} pictures -> {PLOT_DIR}")


if __name__ == "__main__":
    main()
