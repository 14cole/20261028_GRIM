"""Coherent subtraction of two .grim files:  result = A - B  (complex), saved as a new .grim file.
No command line: edit the paths below and run   python subtract_grim.py

Both files must have the same angles, frequencies and polarizations (GRIM checks this and stops if not).
Name the output by its material so plot_grim_heatmaps.py can read eps and mu from the file name, e.g.
    er15.000_ei-1.000_mr2.000_mi-1.500.grim        (eps = 15 - 1j, mu = 2 - 1.5j)
and name the bare-metal result pec.grim.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ------------------------------------------------------------------ settings
GRIM_ROOT = None                        # folder that contains GRIM_Backend; None = find it above this file

FILE_A = r"C:\data\step\er15.000_ei-1.000_mr2.000_mi-1.500.grim"       # stepped body
FILE_B = r"C:\data\clean\er15.000_ei-1.000_mr2.000_mi-1.500.grim"      # clean body
OUTPUT = r"C:\data\subtracted\er15.000_ei-1.000_mr2.000_mi-1.500.grim"
# ---------------------------------------------------------------------------


def find_grim():
    if GRIM_ROOT:
        return Path(GRIM_ROOT).expanduser().resolve()
    for parent in HERE.parents:
        if (parent / "GRIM_Backend").is_dir():
            return parent
    raise SystemExit("Set GRIM_ROOT at the top of this script to the folder that contains GRIM_Backend.")


def subtract(file_a, file_b, output):
    from GRIM_Backend.io.loaders import load_dataset
    a = load_dataset(str(file_a))
    b = load_dataset(str(file_b))
    difference = a.coherent_subtract(b)             # complex A - B; refuses mismatched axes
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    difference.save(str(output))
    print(f"{Path(file_a).name} - {Path(file_b).name} -> {output}")


if __name__ == "__main__":
    sys.path.insert(0, str(find_grim()))
    subtract(FILE_A, FILE_B, OUTPUT)
