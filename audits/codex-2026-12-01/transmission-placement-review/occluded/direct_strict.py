"""Use shipping public certification directly, capture its comparison inputs and cross-check fields."""
import json,os,sys,time,resource
from pathlib import Path
import numpy as np
from unittest.mock import patch
sys.path.insert(0,str(Path(os.environ['GRIM_ROOT'])/'tools/GHOST'))
from ghost_backend.execution.options import cpu_allocation_scope, efficient_defaults
from ghost_backend.twod import solver
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.runs.quality import accuracy_target_policy
ROOT=Path(__file__).resolve().parent
case=sys.argv[1];resolution=int(sys.argv[2]) if len(sys.argv)>2 else 20;t0=time.perf_counter();c0=time.process_time()
raw=(ROOT/'inputs'/(case+'.geo')).read_text()
if resolution!=20:raw=raw.replace(' -20 0 ',' -'+str(resolution)+' 0 ')
snap=build_geometry_snapshot(*parse_geometry(raw))
policy=accuracy_target_policy('standard')
policy.update(complex_max_limit=0.001,complex_rms_limit=.0005,rms_limit_db=.02,max_abs_limit_db=.1,phase_rms_limit_deg=.2,phase_max_limit_deg=1.0,fine_factor=1.5)
record={}
def fields(x):
    return {pol:np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in x['co_solved_samples'][label]]) for pol,label in [('TE','VV'),('TM','HH')]}
orig=solver._finish_certified_2d_pair
def tap(coarse,fine,limits):
    record['coarse']=fields(coarse)
    record['fine']=fields(fine)
    return orig(coarse,fine,limits)
angles=np.arange(0.,360.,2.)
dest=ROOT/'results'/f'{case}-native-{resolution}'
info=dict(policy=policy,common_angular_sweep=angles.tolist(),density=resolution)
try:
    with cpu_allocation_scope(1),patch.object(solver,'_finish_certified_2d_pair',tap):
        result=solver.solve_monostatic_rcs_2d_certified(geometry_snapshot=snap,frequencies_ghz=[6.],
            elevations_deg=angles.tolist(),geometry_units='meters',
            execution_options=dict(efficient_defaults(),assembly_threads=1,blas_threads=1),mesh_convergence_policy=policy)
    mx=result['metadata']
    record['published']=fields(result)
    info.update(ok=True,accepted=mx.get('mesh_convergence_certified'),panels=mx.get('panel_count'),quality=mx.get('quality_gate'),
                mesh_check=mx.get('mesh_convergence'))
except Exception as e:
    info.update(ok=False,reason=str(e))
np.savez_compressed(str(dest)+'.npz',angles=angles,**{f'{level}_{pol}':arr for level,arrays in record.items() for pol,arr in arrays.items()})
info.update(wall_s=time.perf_counter()-t0,cpu_s=time.process_time()-c0,MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
dest.with_suffix('.json').write_text(json.dumps(info,indent=2,default=str)+'\n')
print(case,resolution,info['ok'],info.get('reason','')[:90],flush=True)
