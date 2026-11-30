"""Uninstrumented public-entry reproduction of the reported 4.4 GHz false publication."""
import json,resource,sys,time
from pathlib import Path
start=time.monotonic()
import numpy as np
root=Path(__file__).resolve().parent; checkout=Path(sys.argv[1]).resolve(); margin=sys.argv[2]
sys.path.insert(0,str(checkout/'tools/GHOST'))
from ghost_backend.execution.options import efficient_defaults,cpu_allocation_scope
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
from ghost_backend.io.solver_export import export_solver_result
angles=np.arange(0,360,2);literal=root/'witness/twin.geo';snap=build_geometry_snapshot(*parse_geometry(literal.read_text()))
t=1e-3;f=.8 if margin=='all80' else 1.; maxf=1. if margin=='original' else .8
policy=dict(complex_max_limit=t*maxf,complex_rms_limit=t*f/2,rms_limit_db=20*t*f,max_abs_limit_db=100*t*f,phase_rms_limit_deg=200*t*f,phase_max_limit_deg=1000*t*f,fine_factor=1.5)
record=dict(target=t,limits=policy,guard=margin)
try:
    with cpu_allocation_scope(1):
        result=solve_monostatic_rcs_2d_certified(geometry_snapshot=snap,frequencies_ghz=[4.4],elevations_deg=angles.tolist(),geometry_units='meters',mesh_convergence_policy=policy,execution_options=dict(efficient_defaults(),research_small_job_p3=True,assembly_threads=1,blas_threads=1))
    meta=result['metadata'];export_solver_result(result,str(root/f'witness/{margin}.grim'),source_path=literal.name)
    assert meta['mesh_convergence_certified'] and meta['quality_gate']['passed'] and meta['adaptive_mesh']['strategy']=='submitted_p2_p3'
    with np.load(root/f'witness/{margin}.grim') as z: assert len(z['azimuths'])==180 and (z['azimuths']==angles).all()
    record.update(status='published',pair=meta['mesh_convergence'],strategy=meta['adaptive_mesh'],condition=meta['condition_est_max'])
except ValueError as exc:
    record.update(status='refused',reason=str(exc))
record.update(wall_s=time.monotonic()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
(root/f'witness/{margin}.json').write_text(json.dumps(record,indent=2,default=str)+'\n');print(margin,record['status'],record.get('reason',''))
