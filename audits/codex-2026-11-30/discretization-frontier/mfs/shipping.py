"""Fresh matched-shape shipping solve, timed from geometry read through actual export."""
import argparse,json,resource,sys,time
from pathlib import Path
import numpy as np
from ellipse_spec import configuration,geo,EPS,MU
from holdout_cases import CASES
p=argparse.ArgumentParser()
p.add_argument('repo',type=Path);p.add_argument('case');p.add_argument('order',type=int,choices=[0,1,2,3]);p.add_argument('out',type=Path)
a=p.parse_args(); out=a.out
sys.path.insert(0,str(a.repo.resolve()/'tools/GHOST'))
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.execution.options import automatic_run,cpu_allocation_scope
from ghost_backend.twod import solver
from ghost_backend.io.solver_export import export_solver_result
if a.case=='polygon':
    g=Path(__file__).parent/'fixtures/asymmetric_auto.geo'; freq=2.5
else:
    sides=int(a.case.split('-')[-1]); g=out.with_suffix('.geo'); freq,axes=configuration(a.case); eps,mu=CASES[a.case.split("-")[0]][2:] if a.case.split("-")[0] in CASES else (EPS,MU); g.write_text(geo(sides,axes=axes,eps=eps,mu=mu))
angles=np.arange(0,360,2.); started=time.perf_counter()
snapshot,d=load_geometry_snapshot(str(g.resolve()),{})
settings=automatic_run('monostatic')
ex=dict(settings['execution_options'],assembly_threads=1,blas_threads=1)
kw=dict(geometry_snapshot=snapshot,material_base_dir=d,geometry_units='meters',frequencies_ghz=[freq],elevations_deg=angles.tolist(),solver_method=settings['solver_method'])
if a.order:
    ex.update(factorization='dense',basis_order=a.order,mesh_strategy='global',mesh_grading=False)
    fn=solver.solve_monostatic_rcs_2d
else:
    kw['mesh_convergence_policy']=accuracy_target_policy('standard')
    fn=solver.solve_monostatic_rcs_2d_certified
with cpu_allocation_scope(1): res=fn(**kw,execution_options=ex)
export_solver_result(res,str(out.with_suffix('.grim')),source_path=g.name)
with np.load(out.with_suffix('.grim')) as z:
    np.testing.assert_array_equal(z['azimuths'],angles)
    np.testing.assert_array_equal(z['polarizations'],['VV','HH'])
    f=z['rcs_complex'][:,0,0,:]
    np.savez_compressed(out.with_suffix('.npz'),angles=angles,TE=f[:,0],TM=f[:,1])
m=res['metadata']; out.with_suffix('.json').write_text(json.dumps(dict(shape=a.case,requested_order=a.order,panels=m['panel_count'],order=m['polynomial_degree'],quality=m['quality_gate']['passed'],mesh=m.get('mesh_convergence_certified'),unknowns=m['dense_largest_system'],wall_s=time.perf_counter()-started,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024),indent=2)+'\n')
