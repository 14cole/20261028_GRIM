"""One uninstrumented native entry for an exact submitted geometry."""
import argparse, hashlib, json, resource, sys, time
from pathlib import Path
start=time.perf_counter()
import numpy as np
p=argparse.ArgumentParser(description=__doc__); p.add_argument('root',type=Path); p.add_argument('geo',type=Path);p.add_argument('freq',type=float);p.add_argument('route',choices=['research','stock','P3','stock_standard','stock_tight','P3nograde']); p.add_argument('target',type=float);p.add_argument('folder',type=Path);p.add_argument('--detect',action='store_true');a=p.parse_args()
a.folder.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(a.root.resolve()/'tools/GHOST'))
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution.options import efficient_defaults,cpu_allocation_scope
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified,solve_monostatic_rcs_2d
source=a.geo.read_bytes();original_sha=hashlib.sha256(source).hexdigest(); planning_s=0.
if a.detect:
    sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'detector'))
    from facing import plan_geometry
    planning_start=time.perf_counter()
    mesh_text,detector_record=plan_geometry(source.decode(),frequency_ghz=a.freq,ppw=12,layers=6,gap_max_m=.001,use_projections=True)
    source=mesh_text.encode();planning_s=time.perf_counter()-planning_start
    (a.folder/'generated.geo').write_bytes(source)
t=a.target;policy=dict(complex_max_limit=t,complex_rms_limit=t/2,max_abs_limit_db=100*t,rms_limit_db=20*t,phase_max_limit_deg=1000*t,phase_rms_limit_deg=200*t,fine_factor=1.5)
if a.route=='stock_standard':policy=accuracy_target_policy('standard')
if a.route=='stock_tight':policy=accuracy_target_policy('tight')
opts=dict(efficient_defaults(),assembly_threads=1,blas_threads=1)
if a.route=='research':opts['research_small_job_p3']=True
if a.route.startswith('P3'):
 opts.update(mesh_strategy='global',basis_order=3,factorization='dense')
 if a.route=='P3nograde':opts['mesh_grading']=False
angles=np.arange(0.,360.,2.); record=dict(frequency_ghz=a.freq,route=a.route,target=t,policy=policy,fixture=a.geo.name,sha256=hashlib.sha256(source).hexdigest(),execution_options=opts,starting_geometry_sha256=original_sha,planning_s=planning_s)
try:
 snap=build_geometry_snapshot(*parse_geometry(source.decode())); opts_run=dict(geometry_snapshot=snap,frequencies_ghz=[a.freq],elevations_deg=angles.tolist(),geometry_units='meters',execution_options=opts)
 with cpu_allocation_scope(1):
  if a.route.startswith('P3'):result=solve_monostatic_rcs_2d(**opts_run,strict_quality_gate=True,compute_condition_number=True)
  else:result=solve_monostatic_rcs_2d_certified(**opts_run,mesh_convergence_policy=policy)
 md=result['metadata'];assert md['quality_gate']['passed']; assert a.route.startswith('P3') or md['mesh_convergence_certified']; raw={'angles':angles}
 for label,pol in [('VV','TE'),('HH','TM')]:
  raw[pol]=np.array([complex(row['rcs_amp_real'],row['rcs_amp_imag']) for row in result['co_solved_samples'][label]]);assert len(raw[pol])==len(angles)
 np.savez_compressed(a.folder/'fields.npz',**raw)
 keys=['polynomial_degree','mesh_convergence_certified','condition_est_max','quality_gate','panel_count','mesh_convergence','adaptive_mesh','linear_backend','dense_largest_system'];record.update(status='returned',metadata={k:md.get(k) for k in keys})
except ValueError as exc:record.update(status='refused',reason=str(exc))
record.update(wall_s=time.perf_counter()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024);(a.folder/'record.json').write_text(json.dumps(record,indent=1,default=str)+'\n');print(a.folder.name,record['status'],record.get('reason','')[:160],flush=True)
