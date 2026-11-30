"""Compare public GUI-equivalent Automatic meshing and P1 fixed-mesh factorization routes."""
import argparse,faulthandler,json,sys,time,resource
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('checkout',type=Path);p.add_argument('geometry',type=Path);p.add_argument('mode',choices=['stock','compressed','dense']);p.add_argument('out',type=Path);a=p.parse_args()
sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.execution.options import automatic_run,cpu_allocation_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.twod import solver
from ghost_backend.io.solver_export import export_solver_result
with a.out.with_suffix('.stack').open('w') as trace:
    faulthandler.dump_traceback_later(3,repeat=True,file=trace)
    t=time.perf_counter()
    snap,material_dir=load_geometry_snapshot(str(a.geometry.resolve()),{})
    run=automatic_run('monostatic')
    options=dict(run['execution_options'],assembly_threads=1,blas_threads=1)
    common=dict(geometry_snapshot=snap,frequencies_ghz=[2.5],elevations_deg=list(range(0,360,2)),geometry_units='meters',material_base_dir=material_dir)
    if a.mode=='stock':
        solve=solver.solve_monostatic_rcs_2d_certified
        common.update(mesh_convergence_policy=accuracy_target_policy('standard'),solver_method=run['solver_method'])
    else:
        solve=solver.solve_monostatic_rcs_2d
        options.update(factorization=a.mode,basis_order=1,mesh_strategy='global')
    with cpu_allocation_scope(1):
        res=solve(**common,execution_options=options)
    export_solver_result(res,str(a.out.with_suffix('.grim')),source_path=a.geometry.name)
    faulthandler.cancel_dump_traceback_later()
    meta=res['metadata']
    with np.load(a.out.with_suffix('.grim')) as z:
        np.savez_compressed(a.out.with_suffix('.npz'),TE=z['rcs_complex'][:,0,0,0],TM=z['rcs_complex'][:,0,0,1],angles=z['azimuths'])
    d=dict(wall_s=time.perf_counter()-t,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,options=options,actual_degree=meta.get('polynomial_degree'),factorization=meta['execution_options']['factorization'],n=meta.get('dense_largest_system'),panels=meta.get('panel_count'),quality=meta['quality_gate'],mesh_gate=meta.get('mesh_convergence_certified'))
    a.out.with_suffix('.json').write_text(json.dumps(d,indent=2,default=str)+'\n')
    print(a.mode,d['wall_s'],d['actual_degree'],d['panels'])
