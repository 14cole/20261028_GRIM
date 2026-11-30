"""Bridge the scalar Dirichlet rectangle to the HH channel in shipped GHOST."""
import json,resource,sys,time
from pathlib import Path
import numpy as np
from scipy.constants import c
root=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve()
k=int(sys.argv[2])
out=root/'results'/f'rectangle-k{k}-ghost'
sys.path.insert(0,str(repo/'tools/GHOST'))
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.runs.setup import DEFAULT_QUALITY,two_d_request
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
from ghost_backend.io.solver_export import export_solver_result
angles=np.arange(180.)
a = 0.4 if k == 128 else 0.2
frequency=k*c/(2*np.pi*a*1e9)
fixture=root/'cases'/('rectangle-0p8m.geo' if k == 128 else 'rectangle.geo')
fixture.write_text('Title: reference rectangle\nSegment: rim\nproperties: 2 0 0 0 0\n-.2 -.08 -.2 .08\n-.2 .08 .2 .08\n.2 .08 .2 -.08\n.2 -.08 -.2 -.08\nIBCS_Resistances:\n\nDielectrics:\n')
if k == 128:
    fixture.write_text('Title: scaled reference rectangle\nSegment: rim\nproperties: 2 0 0 0 0\n-.4 -.16 -.4 .16\n-.4 .16 .4 .16\n.4 .16 .4 -.16\n.4 -.16 -.4 -.16\nIBCS_Resistances:\n\nDielectrics:\n')
start=time.perf_counter()
snap,base=load_geometry_snapshot(str(fixture),{})
req=two_d_request([frequency],angles,'meters',True,'standard','monostatic',None)
ans=solve_monostatic_rcs_2d_certified(snap,[frequency],angles.tolist(),geometry_units='meters',
    material_base_dir=base,mesh_convergence_policy=accuracy_target_policy('standard'),solver_method=req['solver_method'],
    quality_thresholds=DEFAULT_QUALITY,execution_options=dict(req['execution_options'],assembly_threads=1,blas_threads=1))
export_solver_result(ans,str(out.with_suffix('.grim')),source_path=fixture.name)
elapsed=time.perf_counter()-start
m=ans['metadata']
z=np.load(out.with_suffix('.grim'))
f=z['rcs_complex'][:,0,0,z['polarizations'].tolist().index('HH')]
ref=np.load(root/f'results/rectangle-k{k}-reference.npz')['field']
data=dict(k=k,frequency_GHz=frequency,panel_count=m.get('panel_count_max'),degree=m.get('polynomial_degree'),
    factorization=m.get('backend_selection',{}).get('selected'),gate=m['mesh_convergence_certified'],quality=m['quality_gate']['passed'],
    geometry_read_to_field_export_s=elapsed,peak_rss_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
    scalar_reference_to_ghost_peak=float(np.max(np.abs(f+np.conj(ref)))/np.max(np.abs(f))),
    scalar_reference_to_ghost_max_relative=float(np.max(np.abs((f+np.conj(ref))/f))))
out.with_suffix('.json').write_text(json.dumps(data,indent=2)+'\n');print(data,flush=True)
