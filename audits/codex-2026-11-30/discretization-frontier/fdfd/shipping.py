"""Reference workload timing with the current public two-channel certified entry."""
import argparse
import json
from pathlib import Path
import resource
import sys
import time
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('repo',type=Path)
p.add_argument('case',choices=('asymmetric','near_gap'))
p.add_argument('out',type=Path)
a=p.parse_args()
base=Path(__file__).resolve().parent
sys.path.insert(0,str(a.repo.resolve()/'tools/GHOST'))
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.runs.setup import DEFAULT_QUALITY,two_d_request
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
from ghost_backend.io.solver_export import export_solver_result
a.out.mkdir(parents=True,exist_ok=False)
start=time.perf_counter()
geo=base/'fixtures'/(a.case+'.geo')
geometry,materials=load_geometry_snapshot(str(geo),{})
angles=list(range(0,360,2))
with cpu_allocation_scope(1):
    r=two_d_request([2.5], angles, 'meters', True, 'standard', 'monostatic',None)
    res=solve_monostatic_rcs_2d_certified(geometry,[2.5],angles,geometry_units='meters',
        material_base_dir=materials,execution_options=r['execution_options'],solver_method=r['solver_method'],
        mesh_convergence_policy=accuracy_target_policy('standard'),quality_thresholds=DEFAULT_QUALITY)
    export_solver_result(res,str(a.out/'export.grim'),source_path=geo.name)
wall=time.perf_counter()-start
with np.load(a.out/'export.grim',allow_pickle=False) as z:
    assert np.array_equal(z['azimuths'],angles) and z['polarizations'].tolist()==['VV','HH']
    T=z['rcs_complex'][:,0,0,:]
m=res['metadata']
with np.load(base/'refs'/(a.case+'_s128.npz')) as z:
    err={p:float(np.max(abs(T[:,j]-z[p]))/np.max(abs(z[p]))) for j,p in enumerate(['TE','TM'])}
d=dict(case=a.case,read_to_fields_s=wall,peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
       error=err,quality=m['quality_gate']['passed'],mesh=m.get('mesh_convergence_certified'),panels=m['panel_count_max'],
       degree=m.get('polynomial_degree'),largest_system=m['dense_largest_system'],backend=m.get('backend_selection'))
(a.out/'run.json').write_text(json.dumps(d,indent=2,default=str)+'\n')
assert d['quality'] and d['mesh']
print(a.case,round(wall,3),err)
