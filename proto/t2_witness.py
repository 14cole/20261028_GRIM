"""Recheck exact quarter-wave witnesses using the solver's own C0."""
from t2_run import *
for j in jobs:
    if 'shift' not in j:continue
    x=j['shift']*c.C0/299792458
    assert abs(x-1)<j['tol'][0]
    y=c.compute_metal_loss_db_many(j['GHz'],0.,layers(j),'te',thickness_scale=x)[0]
    print(j['name'],x,float(y))
    assert abs(y-j['lower'])<1e-5
