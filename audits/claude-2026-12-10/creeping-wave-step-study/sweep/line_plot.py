"""Line plot of subtraction .grim files versus frequency, one curve per file.
No command line: edit the settings and run   python line_plot.py
Use it to see where one material (or impedance) does better than another across the band.
"""
import sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

# ---------------- settings ----------------
REPO_ROOT = r"C:\path\to\repository"        # folder that contains GRIM_Backend
FOLDER = r"C:\data\subtraction"
FILES = None                          # None = every subtraction_*.grim in FOLDER, or a list of file names to plot
REFERENCE = None                      # None = plot the file's own dB unit, or a file name in FOLDER
#                                       (e.g. the bare-metal subtraction) to plot dB relative to it
AZIMUTH_DEG = 0.0
ELEVATION_DEG = 0.0
POLARIZATION = "VV"
OUTPUT_PNG = "subtraction_vs_frequency.png"
# ------------------------------------------

sys.path.insert(0, str(REPO_ROOT))
from GRIM_Backend.io.loaders import load_dataset


def read(path):
    """Frequencies (GHz), linear power and dB (file's own unit) at the chosen angle and polarization."""
    d = load_dataset(str(path)).convert_axis_units(azimuth="deg", elevation="deg", frequency="GHz")
    az = int(np.argmin(np.abs(d.azimuths - AZIMUTH_DEG)))
    el = int(np.argmin(np.abs(d.elevations - ELEVATION_DEG)))
    pol = d.polarizations.tolist().index(POLARIZATION)
    frequencies = np.asarray(d.frequencies, float)
    power = np.asarray(d.power[az, el, :, pol], float)
    db = np.array([float(d.linear_to_default_db(p, f, eps=0)) for p, f in zip(power, frequencies)])
    return frequencies, power, db, d.default_log_unit()


folder = Path(FOLDER)
paths = [folder / name for name in FILES] if FILES else sorted(folder.glob("subtraction_*.grim"))
if not paths:
    raise SystemExit(f"No subtraction_*.grim files in {folder}")
reference = read(folder / REFERENCE) if REFERENCE else None

plt.figure(figsize=(9, 5.5))
unit = "dB"
for path in paths:
    if REFERENCE and path.name == REFERENCE:
        continue
    frequencies, power, db, unit = read(path)
    if reference:
        if not np.allclose(frequencies, reference[0]):
            raise SystemExit(f"{path.name} and {REFERENCE} do not have the same frequencies.")
        db = 10 * np.log10(power / reference[1])
    plt.plot(frequencies, db, marker="o", ms=3, label=path.stem.replace("subtraction_", ""))

if reference:
    plt.axhline(0, color="black", lw=1)
    plt.ylabel(f"step - clean, relative to {Path(REFERENCE).stem} (dB)")
else:
    plt.ylabel(f"step - clean ({unit})")
plt.xlabel("frequency (GHz)")
plt.title(f"{POLARIZATION}, azimuth {AZIMUTH_DEG:g} deg, elevation {ELEVATION_DEG:g} deg")
plt.grid(alpha=0.3)
plt.legend(fontsize=8, ncol=2)
plt.tight_layout()
plt.savefig(OUTPUT_PNG, dpi=200)
print(f"{len(paths)} files -> {OUTPUT_PNG}")
plt.show()
