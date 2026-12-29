"""In memory: 512 more random corners among the cases if there are more than eight tolerances, then f_verify."""
import numpy as np, ibc.robust_design as R
from scipy.stats import qmc
old = R.bound_scenarios
def more(count, dimensions, seed):
    cases = old(count, dimensions, seed)
    return cases if dimensions <= 8 else np.vstack((cases, np.sign(2*qmc.Sobol(dimensions, scramble=True, seed=1).random_base2(9) - 1)))
R.bound_scenarios = more
exec(open('f_verify.py').read())
