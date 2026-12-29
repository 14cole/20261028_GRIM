"""In memory: Verify climbs at every frequency and angle, as Inverse Design does for its listed designs, then f_verify."""
import numpy as np, ibc.robust_design as R
R.peaks = lambda grid: np.arange(grid.size)
exec(open('f_verify.py').read())
