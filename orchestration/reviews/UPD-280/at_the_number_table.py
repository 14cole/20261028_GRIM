"""at_the_number_table.py FOLDER REFERENCES [floor=-40]: the table behind at_the_number.py.

For every CASE.npz in FOLDER: its looks within 3 and 1 dB of the reference, above the floor. The reference is
REFERENCES/NAME_GHZ.npz if there is one (1.5 and 3 GHz), else the mesh NAME_10_frontal solved at the same frequency.
"""
import pathlib
import sys

import numpy as np

folder, given = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
floor = float(next((each[6:] for each in sys.argv[3:] if each.startswith("floor=")), -40))
level = lambda path: 20 * np.log10(np.maximum(np.abs(np.load(path)["F"]), 1e-30)) + 10 * np.log10(4 * np.pi)
for path in sorted(folder.glob("*.npz")):
    name, ghz = path.stem.split("@")
    ghz, word = (ghz.split("_") + [""])[:2]
    body = name.split("_")[0]
    fine = given / f"{body}_{float(ghz):g}.npz"
    if not fine.exists() or word:
        fine = folder / f"{body}_10_frontal@{ghz}{'_' + word if word else ''}.npz"
    if not fine.exists() or fine == path:
        continue
    a, b = level(path), level(fine)
    seen = b >= floor
    d = np.abs(a - b)[seen]
    print(f"{name:22s} {ghz:>5s} GHz {word or 'Full wave':9s}: {100 * (d <= 3).mean():5.1f}% within 3 dB, "
          f"{100 * (d <= 1).mean():5.1f}% within 1 dB, most {d.max():4.1f} dB, {seen.sum()} looks; against {fine.stem}")
