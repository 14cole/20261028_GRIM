"""Heat map of RCS versus Re(mu) and Im(mu) from a folder of .grim files.
Edit the settings and run:  python simple_mu_heatmap.py
File names:  subtraction_<eps_real>_<eps_imag>_<mu_real>_<mu_imag>.grim   e.g. subtraction_18.0_-2.0_10.0_0.0.grim
"""
import sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

# ---------------- settings ----------------
GRIM_ROOT = r"C:\path\to\repository"        # folder that contains GRIM_Backend
FOLDER = r"C:\data\subtracted"
AZIMUTH_DEG = 0.0
ELEVATION_DEG = 0.0
FREQUENCY_GHZ = 10.0
POLARIZATION = "VV"
OUTPUT_PNG = "mu_heatmap.png"
# ------------------------------------------

sys.path.insert(0, GRIM_ROOT)
from GRIM_Backend.io.loaders import load_dataset

points = {}                                  # (mu_real, mu_imag) -> RCS in dB
unit = "dB"
for path in sorted(Path(FOLDER).glob("subtraction_*.grim")):
    eps_real, eps_imag, mu_real, mu_imag = (float(v) for v in path.stem.split("_")[1:5])
    d = load_dataset(str(path)).convert_axis_units(azimuth="deg", elevation="deg", frequency="GHz")
    az = int(np.argmin(np.abs(d.azimuths - AZIMUTH_DEG)))          # nearest stored value
    el = int(np.argmin(np.abs(d.elevations - ELEVATION_DEG)))
    fr = int(np.argmin(np.abs(d.frequencies - FREQUENCY_GHZ)))
    pol = d.polarizations.tolist().index(POLARIZATION)
    power = float(d.power[az, el, fr, pol])
    points[(mu_real, mu_imag)] = float(d.linear_to_default_db(power, float(d.frequencies[fr]), eps=0))
    unit = d.default_log_unit()

if not points:
    raise SystemExit(f"No subtraction_*.grim files in {FOLDER}")

mu_reals = sorted({k[0] for k in points})
mu_imags = sorted({k[1] for k in points})
grid = np.full((len(mu_imags), len(mu_reals)), np.nan)             # missing materials stay blank
for (mu_real, mu_imag), value in points.items():
    grid[mu_imags.index(mu_imag), mu_reals.index(mu_real)] = value

plt.figure(figsize=(7, 5.5))
plt.pcolormesh(mu_reals, mu_imags, np.ma.masked_invalid(grid), shading="nearest", cmap="viridis")
plt.colorbar(label=f"RCS ({unit})")
plt.xlabel("Re(mu)")
plt.ylabel("Im(mu)  (negative = loss)")
plt.title(f"{POLARIZATION}, {FREQUENCY_GHZ:g} GHz, azimuth {AZIMUTH_DEG:g} deg, elevation {ELEVATION_DEG:g} deg")
plt.tight_layout()
plt.savefig(OUTPUT_PNG, dpi=200)
print(f"{len(points)} files -> {OUTPUT_PNG}")
plt.show()
