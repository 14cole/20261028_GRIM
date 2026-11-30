"""Run the public controller once, writing angular fields and decision records."""
import argparse
import json
import resource
import sys
import time
from pathlib import Path
import numpy as np

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('checkout', type=Path)
parser.add_argument('fixture', type=Path)
parser.add_argument('out', type=Path)
parser.add_argument('--frequency', type=float, default=4.2)
parser.add_argument('--target', type=float, default=1e-3)
parser.add_argument('--mode', choices=['research','shipping','single','bistatic','specified','invalid','direct-p2','direct-p3'], default='research')
parser.add_argument('--backend', choices=['automatic','dense','compressed'], default='automatic')
parser.add_argument('--ppw', type=int)
parser.add_argument('--condition-limit',type=float)
parser.add_argument('--second-frequency',type=float)
a=parser.parse_args(); sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import efficient_defaults, cpu_allocation_scope
from ghost_backend.twod import solver
geo=a.fixture.read_text()
if a.ppw:
    import re
    geo=re.sub(r'(properties: \d+) [-\d]+',rf'\g<1> {-a.ppw}',geo)
snap=build_geometry_snapshot(*parse_geometry(geo))
t=a.target
policy=dict(complex_rms_limit=t/2,complex_max_limit=t,rms_limit_db=t*20,max_abs_limit_db=t*100,
            phase_rms_limit_deg=t*200,phase_max_limit_deg=t*1000)
opts=dict(efficient_defaults(),factorization=a.backend,assembly_threads=1,blas_threads=1)
if a.mode not in ('shipping','direct-p2','direct-p3'): opts['research_small_job_p3']=True if a.mode!='invalid' else 'yes'
angles=np.arange(0,360,2)
kw=dict(geometry_snapshot=snap,frequencies_ghz=[a.frequency],elevations_deg=angles.tolist(),geometry_units='meters',mesh_convergence_policy=policy)
if a.condition_limit is not None: kw['quality_thresholds']={'condition_est_max':a.condition_limit}
if a.second_frequency is not None: kw['frequencies_ghz'].append(a.second_frequency)
fn=solver.solve_monostatic_rcs_2d_certified
if a.mode=='single':
    fn=solver.solve_monostatic_rcs_2d_certified_single_polarization; kw.update(polarization='TE',solver_method='auto')
if a.mode=='specified' or a.mode.startswith('direct-'):
    fn=solver.solve_monostatic_rcs_2d; kw.pop('mesh_convergence_policy'); kw.update(strict_quality_gate=True,compute_condition_number=True)
    if a.mode.startswith('direct-'):opts.update(mesh_strategy='global',basis_order=int(a.mode[-1]))
if a.mode=='bistatic':
    fn=solver.solve_bistatic_rcs_2d_certified; kw.pop('elevations_deg');kw.update(incidence_angles_deg=[0],observation_angles_deg=angles.tolist())
a.out.mkdir(exist_ok=True,parents=True); (a.out/'input.geo').write_text(geo)
record=dict(policy=policy,options=opts,mode=a.mode,version=str(a.checkout),ghz=a.frequency); start=time.perf_counter()
try:
    with cpu_allocation_scope(1): result=fn(**kw,execution_options=opts)
    meta=result['metadata'];record.update(passed=True,metadata=meta)
    raw={'angles':angles};channels=(result.get('co_solved_samples') or {'VV':result['samples']})
    for channel,samples in channels.items():
        if a.second_frequency is not None:
            raw['sample_angles']=np.array([r['theta_inc_deg'] for r in samples])
            raw['sample_ghz']=np.array([r['frequency_ghz'] for r in samples])
        raw['TE' if channel=='VV' else 'TM']=np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in samples])
    np.savez_compressed(a.out/'fields.npz',**raw)
except Exception as ex:
    import traceback
    record.update(passed=False,error_type=type(ex).__name__,reason=str(ex),traceback=traceback.format_exc())
record.update(wall=time.perf_counter()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
(a.out/'record.json').write_text(json.dumps(record,indent=1,default=str)+'\n')
print(a.out.name,record['passed'],record.get('reason',''),record.get('metadata',{}).get('adaptive_mesh',{}).get('strategy'))
