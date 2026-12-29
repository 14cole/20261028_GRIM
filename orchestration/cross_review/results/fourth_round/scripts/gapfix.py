"""gapfix.py: trial for the split by one missing look: the limit of a gap gets the spread of the usual steps around it on top."""
import numpy as np; from both import *; import inspect
src = inspect.getsource
def trial(steps, _was=new_s.missing_steps):
    gaps = _was(steps); steps = np.asarray(steps, float)
    for i in np.flatnonzero(gaps):
        near = np.r_[steps[max(0, i-6):i], steps[i+1:i+7]]; near = near[near < steps[i] / 1.5]
        if len(near) > 3 and steps[i] <= 2.5 * np.median(near) + np.ptp(near) + 1e-9: gaps[i] = False
    return gaps
def count(missing):
    k = {}
    for step, dec in ((.25, 1), (.15, 1), (1.5, 0), (2.5, 0), (.35, 1), (1/3, 1), (.4, 1), (1., 0)):
        a = np.round(7.05 + step * np.arange(int(60 / step)), dec); n = len(a); s = [len(new_g.aperture_bands(range(n - missing), np.delete(a, range(i, i + missing)))[0]) > 1 for i in range(4, n - 4 - missing)]; k[f'{step:.3g}/{dec}'] = f'{sum(s)} of {len(s)}'
    return k
for m in (1, 2, 3): print(m, 'missing, as it is', count(m))
new_g.missing_steps = trial
for m in (1, 2, 3): print(m, 'missing, trial   ', count(m))
