"""One translated pair and one hard refusal per arithmetic choice, at shipping defaults."""
import json
import sys
import time
from pathlib import Path
import numpy as np
from trial import HERE, thin_gap, install
from reference import full_reference
from blocks import make_z

mode = sys.argv[1]
install(mode)
res = HERE/'results'
rows = []
fields = {}

def call(z):
    o, s = (tuple(z[prefix + name] for name in ('p0', 'p1', 'n')) for prefix in ('o','s'))
    # No rtol or max_depth override, default production P3 near-pair policy.
    return thin_gap.thin_gap_moments(o, s, z['k'], z['obs_normal_deriv'], True, True, degree=3)[0]

def norm(x):
    return np.linalg.norm(x.reshape(2,-1), axis=1)

a = np.deg2rad(219)
v = .001*np.array([np.cos(a),np.sin(a)])
n = np.array([-v[1],v[0]])
o = np.array([3.,-1.])
h = 7e-6
dx = .042
y = np.array([o, o+v])[::-1]
x = np.array([o+(1+dx)*v+h*n, o+(1.6+dx)*v+1.3*h*n])[::-1]
for der in (False, True):
    for k in (81.,126.2-4.2j):
        name=f'{int(der)}_{k}'
        z=make_z(x,y,k,der)
        refs=[full_reference(z, q) for q in (128,256)]
        fields[name+'_128'],fields[name+'_256']=refs
        denominator=1e-9*np.maximum(norm(refs[1]), np.finfo(float).eps)
        row=dict(k=str(k), observation_derivative=der,ref_norm=norm(refs[1]).tolist(),ref_spread_over_allowance=(norm(refs[1]-refs[0])/denominator).tolist())
        start=time.perf_counter()
        try:
            got=call(z);fields[name+'_got']=got
            row.update(status='completed',error_over_allowance=(norm(got-refs[1])/denominator).tolist())
        except FloatingPointError as exc:
            row.update(status='refused',message=str(exc))
        row['seconds']=time.perf_counter()-start
        rows.append(row)
        print(mode,name,row['status'],row.get('error_over_allowance') or row.get('message'),flush=True)
        (res/(mode+'-pair.json')).write_text(json.dumps(rows,indent=2)+'\n')
# The low-frequency partial-overlap hard control has an independently checked >3% K00
# error on one depth-24 subinterval in guard/hard_control.py.
z=make_z(np.array([[-.346591e-3,4.11e-14],[.489321e-3,4.11e-14]]), np.array([[0.,0.],[1e-3,0.]]),1e-6,True)
try:
    got=call(z);fields['hard_got']=got;hard=dict(status='completed')
except FloatingPointError as exc:
    hard=dict(status='refused',message=str(exc))
(res/(mode+'-hard.json')).write_text(json.dumps(hard,indent=2)+'\n')
np.savez_compressed(res/(mode+'-pair.npz'),**fields,x=x,y=y)
