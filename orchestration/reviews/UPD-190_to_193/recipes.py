"""FREDDY, Material Mix: random recipes with random limits stay inside them and add to one; small shares are drawn too. Needs the checkout's tools/FREDDY on PYTHONPATH."""
import sys, time, inspect
import numpy as np
from ibc import design_search as d
print(inspect.signature(d.draw_recipe)); print((d.draw_recipe.__doc__ or '')[:600])
import random; draw = random.Random(7); rng = np.random.default_rng(7); bad = 0; n = 0; t0 = time.time(); worst = 0.
while time.time() - t0 < 25:
    k = int(rng.integers(1, 7))
    lower = np.where(rng.random(k) < .4, 0., rng.random(k)/k*rng.random()); room = 1. - lower.sum()
    upper = np.minimum(1., lower + np.where(rng.random(k) < .3, 1., rng.random(k)*2/k))
    if rng.random() < .3: i = int(rng.integers(k)); upper[i] = min(1., lower[i] + 10.**rng.uniform(-6, -1))
    if upper.sum() < 1. or lower.sum() > 1.: continue
    try: x = np.asarray(d.draw_recipe(draw, lower.tolist(), upper.tolist()), float)
    except Exception as e: bad += 1; print('ERROR', type(e).__name__, e, lower, upper); break
    n += 1; off = max(abs(x.sum() - 1.), float(np.max(lower - x)), float(np.max(x - upper))); worst = max(worst, off)
    if off > 1e-9: bad += 1; print('OUT', off, lower, upper, x) if bad < 6 else None
print('draws', n, 'outside', bad, 'worst', worst)
# how the shares of the first two are spread: 0 to 1 % and 0 to 100 %
for up in (.01, 1.):
    xs = np.array([d.draw_recipe(draw, [0., 0.], [1., up])[1] for _ in range(20000)])
    print('share allowed up to', up, ': part of the draws below 0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3:', [round(float((xs < v).mean()), 3) for v in (.0003, .001, .003, .01, .03, .1, .3)])
