import argparse
from collections import Counter
import json, os, sys, time, resource
from pathlib import Path
start=time.perf_counter()
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('root',type=Path)
p.add_argument('case')
p.add_argument('method',choices=['original','trial'])
p.add_argument('out',type=Path)
a=p.parse_args()
sys.path.insert(0,str(a.root.resolve()/'tools/GHOST'))
from ghost_backend.execution.options import cpu_allocation_scope,efficient_defaults
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.twod.assembly import kernels
from ghost_backend.twod import solver
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.io.solver_export import export_solver_result
from trial import analytic

base=Path(__file__).resolve().parent
name,ghz,n,units,policy={
    'cambered':('cambered',2.,180,'inches','auto'),
    'held':('held',4.347601665727379,360,'meters','auto'),
    'dielectric':('dielectric',8.,360,'meters','auto'),
    'diel15':('dielectric',15.,360,'meters','auto'),
    'poly':('dielectric',8.,360,'meters','fixed'),
}[a.case]
theta=np.arange(n)*360/n
times=Counter();calls=Counter()
fn=kernels.plane_wave_moments if a.method=='original' else analytic
def trial(*args):
    t=time.perf_counter()
    try:return fn(*args)
    finally:
        key=str(args[-1]);times[key]+=time.perf_counter()-t;calls[key]+=1
kernels.plane_wave_moments=trial
src=(base/'inputs'/(name+'.geo')).read_text()
snapshot=build_geometry_snapshot(*parse_geometry(src))
opts=dict(efficient_defaults(),assembly_threads=1,blas_threads=1)
kw=dict(geometry_snapshot=snapshot,frequencies_ghz=[ghz],elevations_deg=theta.tolist(),geometry_units=units,execution_options=opts)
with cpu_allocation_scope(1):
    tcall=time.perf_counter()
    if policy=='auto':
        value=solver.solve_monostatic_rcs_2d_certified(**kw,mesh_convergence_policy=accuracy_target_policy('standard'))
    else:
        opts.update(mesh_strategy='global',basis_order=3,mesh_grading=False,factorization='dense')
        value=solver.solve_monostatic_rcs_2d(**kw,strict_quality_gate=True,compute_condition_number=True)
    solve=time.perf_counter()-tcall
a.out.parent.mkdir(parents=True,exist_ok=True)
export_solver_result(value,str(a.out.with_suffix('.grim')),source_path=str(base/'inputs'/(name+'.geo')))
meta=value['metadata']
rec=dict(case=a.case,engine=a.method,angles=n,policy=policy,wall_inside=time.perf_counter()-start,solve_s=solve,
      moment_s=dict(times),moment_calls=dict(calls),rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
      solve_meta={k:meta.get(k) for k in ('panel_count','polynomial_degree','linear_backend','dense_largest_system','residual_norm_max','mesh_convergence_certified','quality_gate')},
      native=sorted({Path(x.split()[-1]).name for x in Path('/proc/self/maps').read_text().splitlines() if 'libghost_' in x and '.so' in x}))
a.out.with_suffix('.json').write_text(json.dumps(rec,indent=2,default=str))
print(a.out.name,rec['wall_inside'], rec['moment_s'],meta.get('panel_count'),meta.get('linear_backend'),flush=True)
