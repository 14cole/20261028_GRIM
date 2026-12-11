"""Heat maps of the step-minus-clean result versus surface resistance and reactance.
No command line: edit the settings and run   python ibc_plot.py

Reads SUBTRACTION_DIR/subtraction_<R>_<X>.grim (written by ibc_sweep.py) and saves one picture per frequency.
MATERIALS marks real materials: FREDDY converts each material file and thickness (on metal) to its
equivalent surface impedance at each frequency, and the point is drawn there.
"""
import sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent

# ---------------- settings ----------------
REPO_ROOT = r"C:\path\to\repository"        # folder that contains GRIM_Backend and tools
SUBTRACTION_DIR = HERE / "ibc_output" / "subtraction"
PLOT_DIR = HERE / "ibc_output" / "heatmaps"

AZIMUTH_DEG = 0.0
ELEVATION_DEG = 0.0
POLARIZATION = "VV"                   # VV carries the creeping wave
FREQUENCIES_GHZ = None                # None = every frequency in the files, or a list such as [8.0, 10.0]
RELATIVE_TO_BARE_METAL = True         # True: dB relative to subtraction_0.0_0.0.grim; False: the file's own dB unit

# Optional points.  (label, material file, thickness in inches); file columns are
# frequency_hz,eps_real,eps_imag,mu_real,mu_imag.  Leave the list empty for no points.
MATERIALS = [
    # ("my magram 0.030 in", r"C:\data\materials\my_magram.csv", 0.030),
]
# ------------------------------------------

sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(REPO_ROOT) / "tools" / "FREDDY"))
from GRIM_Backend.io.loaders import load_dataset


def material_impedance(material_file, thickness_in, frequency_ghz):
    """Equivalent surface impedance (ohms) of the material on metal, from FREDDY."""
    from ibc.compute import LoadedLayer, compute_stack_impedance_many
    from ibc.io import read_material_table
    layer = LoadedLayer(thickness_in * 0.0254, False, 0.0, read_material_table(Path(material_file)), None)
    return compute_stack_impedance_many([frequency_ghz], [layer], "pec")[0]


data = {}                                    # (R, X) -> dataset
for path in sorted(Path(SUBTRACTION_DIR).glob("subtraction_*.grim")):
    r, x = (float(v) for v in path.stem.split("_")[1:3])
    data[(r, x)] = load_dataset(str(path)).convert_axis_units(azimuth="deg", elevation="deg", frequency="GHz")
if not data:
    raise SystemExit(f"No subtraction_*.grim files in {SUBTRACTION_DIR}")
if RELATIVE_TO_BARE_METAL and (0.0, 0.0) not in data:
    raise SystemExit("RELATIVE_TO_BARE_METAL needs subtraction_0.0_0.0.grim; include R = 0, X = 0 or set it to False.")

first = next(iter(data.values()))
az = int(np.argmin(np.abs(first.azimuths - AZIMUTH_DEG)))
el = int(np.argmin(np.abs(first.elevations - ELEVATION_DEG)))
pol = first.polarizations.tolist().index(POLARIZATION)
resistances = sorted({k[0] for k in data})
reactances = sorted({k[1] for k in data})
Path(PLOT_DIR).mkdir(parents=True, exist_ok=True)

for frequency in (FREQUENCIES_GHZ or first.frequencies.tolist()):
    fr = int(np.argmin(np.abs(first.frequencies - frequency)))
    frequency = float(first.frequencies[fr])
    grid = np.full((len(reactances), len(resistances)), np.nan)        # missing cases stay blank
    for (r, x), d in data.items():
        power = float(d.power[az, el, fr, pol])
        if RELATIVE_TO_BARE_METAL:
            value = 10 * np.log10(power / float(data[(0.0, 0.0)].power[az, el, fr, pol]))
        else:
            value = float(d.linear_to_default_db(power, frequency, eps=0))
        grid[reactances.index(x), resistances.index(r)] = value

    plt.figure(figsize=(7.5, 5.8))
    if RELATIVE_TO_BARE_METAL:
        limit = float(np.nanmax(np.abs(grid)))
        plt.pcolormesh(resistances, reactances, grid, shading="nearest", cmap="RdBu_r", vmin=-limit, vmax=limit)
        plt.colorbar(label="step - clean, relative to bare metal (dB)")
    else:
        plt.pcolormesh(resistances, reactances, grid, shading="nearest", cmap="viridis")
        plt.colorbar(label=f"step - clean ({first.default_log_unit()})")
    for label, material_file, thickness_in in MATERIALS:
        z = material_impedance(material_file, thickness_in, frequency)
        plt.plot(z.real, z.imag, "o", ms=8, mfc="white", mec="black", mew=1.5, clip_on=False)
        plt.annotate(f"{label}\n{z.real:.0f} {z.imag:+.0f}j ohm", (z.real, z.imag), xytext=(7, 5),
                     textcoords="offset points", fontsize=8)
    plt.xlabel("surface resistance (ohms)")
    plt.ylabel("surface reactance (ohms)")
    plt.title(f"{POLARIZATION}, {frequency:g} GHz, azimuth {AZIMUTH_DEG:g} deg")
    plt.tight_layout()
    plt.savefig(Path(PLOT_DIR) / f"ibc_heatmap_{frequency:g}GHz.png", dpi=200)
    plt.close()
    print(f"saved ibc_heatmap_{frequency:g}GHz.png")
