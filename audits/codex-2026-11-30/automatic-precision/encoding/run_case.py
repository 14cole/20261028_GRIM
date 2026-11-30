"""Run one public Automatic job and retain its native decision metadata."""
import argparse
import json
import resource
import sys
import time
from pathlib import Path

import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('checkout', type=Path)
parser.add_argument('name', choices=['original', 'eight', 'L2', 'L4', 'L8'])
parser.add_argument('frequency', type=int)
parser.add_argument('target', choices=['standard','1e-3','1e-4'])
parser.add_argument('output', type=Path)
parser.add_argument('--ppw', type=int)
a = parser.parse_args()
sys.path.insert(0, str(a.checkout.resolve() / 'tools/GHOST'))
from ghost_backend.execution.options import cpu_allocation_scope, efficient_defaults
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified

vertices = np.array([(0,0),(.063,0),(.075,.020),(.047,.040),(.019,.031),(-.009,.013)])[::-1]
ts = [0.]
if a.name == 'eight':
    ts = np.arange(8) / 8
elif a.name.startswith('L'):
    depth = int(a.name[1:])
    starts = [0.5**(k+1) for k in range(1,depth+1)]
    ts = sorted([0.,.5]+starts+[1-x for x in starts])
sub = np.array([x+t*(y-x) for x,y in zip(vertices,np.roll(vertices,-1,axis=0)) for t in ts]);
lines = ['Title: equivalent input study','Segment: conductor',f'properties: 2 {-(a.ppw or 0)} 0 0 0']
for x,y in zip(sub,np.roll(sub,-1,axis=0)):
    lines.append(' '.join(format(v,'.17g') for v in (*x,*y)))
lines += ['IBCS_Resistances:','','Dielectrics:','']
a.output.mkdir(exist_ok=True,parents=True)
prefix = a.output / f'{a.frequency}-{a.name}-{a.target}'
if a.ppw is not None:
    prefix = a.output / (prefix.name+f'-w{a.ppw}')
fp = prefix.with_suffix('.geo'); fp.write_text('\n'.join(lines))
policy = accuracy_target_policy('standard')
if a.target != 'standard':
    t = float(a.target)
    policy.update(complex_max_limit=t,complex_rms_limit=t/2,rms_limit_db=20*t,max_abs_limit_db=100*t,phase_rms_limit_deg=200*t,phase_max_limit_deg=1000*t)
angles = np.arange(0,360,2)
record = dict(frequency_ghz=a.frequency,encoding=a.name,target=a.target,policy=policy,primitives=len(sub),ppw=a.ppw)
start = time.monotonic()
try:
    snap = build_geometry_snapshot(*parse_geometry(fp.read_text()))
    with cpu_allocation_scope(1):
        result = solve_monostatic_rcs_2d_certified(geometry_snapshot=snap, frequencies_ghz=[a.frequency], elevations_deg=angles.tolist(), geometry_units='meters', mesh_convergence_policy=policy, execution_options=dict(efficient_defaults(),assembly_threads=1,blas_threads=1))
    meta = result['metadata']; fields = {'angles':angles}
    for ch, pol in [('VV','TE'),('HH','TM')]:
        fields[pol] = np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in result['co_solved_samples'][ch]])
        assert fields[pol].shape == (180,) and np.isfinite(fields[pol]).all()
    np.savez_compressed(prefix.with_suffix('.npz'),**fields)
    keys = ['mesh_convergence_certified','panel_count','polynomial_degree','quality_gate','mesh_convergence','adaptive_mesh','dense_largest_system','linear_backend','condition_est_max']
    record.update(status='returned', metadata={k:meta.get(k) for k in keys})
except Exception as exc:
    record.update(status='refused', error=f'{type(exc).__name__}: {exc}')
record.update(solver_wall=time.monotonic()-start, peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
prefix.with_suffix('.json').write_text(json.dumps(record,indent=1,default=str)+'\n')
