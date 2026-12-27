r"""Is a result that was made in GRIM from the files of this folder the expected one? Started in GRIM's folder:

    .venv\Scripts\python.exe FOLDER\same.py BUILT.grim                     an Assembly vehicle
    .venv\Scripts\python.exe FOLDER\same.py SOLVED.grim expected_po.npz    a result of the PO Solver
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid

built = RcsGrid.load(sys.argv[1])
expected = np.load(Path(__file__).with_name(Path((sys.argv[2:] or ['expected.npz'])[0]).name), allow_pickle=False)
for name in ('azimuths', 'elevations', 'frequencies', 'polarizations'):
    if [str(each) for each in getattr(built, name)] != [str(each) for each in expected[name]]:
        sys.exit(f'WRONG: other {name}: {getattr(built, name)} instead of {expected[name]}')
off = np.abs(np.asarray(built.rcs) - expected['field']).max() / np.abs(expected['field']).max()
print('RIGHT' if off < 1e-5 else 'WRONG', f'off by {off:.1e} of the strongest value')
