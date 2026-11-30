"""Trace accepted and rejected mesh steps through the shipping solve and store each complex field."""
from pathlib import Path
import numpy as np
import argparse,resource,json,sys,time,hashlib,traceback
p=argparse.ArgumentParser()
p.add_argument('checkout',type=Path);p.add_argument('geo',type=Path);p.add_argument('out',type=Path);p.add_argument('--freq',type=float,default=6.)
p.add_argument('--gate',choices=['standard','precise','tight'],default='precise')
p.add_argument('--route',default='automatic');p.add_argument('--angles',type=int,default=180)
p.add_argument('--fixed-p',type=int);p.add_argument('--coarse',type=float,default=4.)
a=p.parse_args();sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.execution.options import automatic_run,cpu_allocation_scope,current_options,execution_scope
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod import solver
from ghost_backend.io.solver_export import export_solver_result
a.out.mkdir(exist_ok=True,parents=True)
geo=a.geo.read_text();snapshot=build_geometry_snapshot(*parse_geometry(geo))
angles=np.arange(0,360,360/a.angles)
opts=dict(automatic_run('monostatic')['execution_options'],factorization=a.route,assembly_threads=1,blas_threads=1)
policy=accuracy_target_policy('tight' if a.gate=='tight' else 'standard')
if a.gate=='precise':policy.update(rms_limit_db=.002,max_abs_limit_db=.01,complex_rms_limit=5e-5,complex_max_limit=1e-4,phase_rms_limit_deg=.02,phase_max_limit_deg=.1)
orig=solver.solve_monostatic_rcs_2d
rpc=solver._finish_certified_2d_pair
steps=[];gates=[];arrays={'azimuth':angles}
from functools import wraps
from ghost_backend.twod.adaptive_geometry import protected_vertices
protected=protected_vertices(snapshot,1.)
build=solver._build_panels
@wraps(build)
def captured(*args,**kw):
 result=build(*args,**kw)
 pts=np.array([[*p.p0,*p.p1] for p in result])
 i=len(steps)
 arrays[f'{i}_endpoints']=pts
 arrays[f'{i}_owner']=np.array([p.name for p in result])
 arrays[f'{i}_corner']=np.array([[protected.at(p.p0),protected.at(p.p1)] for p in result])
 return result
solver._build_panels=captured
def wrap(**kw):
 options=current_options()
 s=kw['geometry_snapshot']
 trace={'p':options['basis_order'],'mesh':options['mesh_strategy'],'coarse':s.get('_2d_hp_coarsening'),'refine':str(s.get('_2d_hp_refinements',{})),'start':time.perf_counter()-t}
 t1=time.perf_counter();r=orig(**kw);m=r['metadata']
 for pol,rows in r['co_solved_samples'].items():
  arrays[f'{len(steps)}_{pol}']=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in rows])
 trace.update(panels=m['panel_count'],n=m['dense_largest_system'],backend=m.get('linear_backend'),residual=m.get('residual_norm_max'),cond={k:v['values'].get('condition_est_max') for k,v in m['quality_gate']['channels'].items()},seconds=time.perf_counter()-t1)
 steps.append(trace)
 return r
def guard(base,fine,pol):
 d={c:float(np.max(abs(arrays[f'{len(steps)-2}_{c}']-arrays[f'{len(steps)-1}_{c}']))/np.max(abs(arrays[f'{len(steps)-1}_{c}']))) for c in ('VV','HH')}
 try:r=rpc(base,fine,pol)
 except Exception as e:gates.append(dict(step=len(steps)-1,passed=False,manual_peak=d,reason=str(e)));raise
 gates.append(dict(step=len(steps)-1,passed=True,manual_peak=d,limits=pol,mesh_convergence=r['metadata'].get('mesh_convergence')))
 return r
def serial(x):
 if isinstance(x,np.generic):return x.item()
 if isinstance(x,np.ndarray):return x.tolist()
 return str(x)
solver.solve_monostatic_rcs_2d=wrap;solver._finish_certified_2d_pair=guard
status='ok';msg='';hp_meta=None
t=time.perf_counter()
try:
 with cpu_allocation_scope(1):
  kwargs=dict(geometry_snapshot=snapshot,frequencies_ghz=[a.freq],elevations_deg=angles.tolist(),geometry_units='meters')
  if a.fixed_p:
   snapshot['_2d_hp_coarsening']=a.coarse;snapshot['_2d_hp_refinements']={}
   with execution_scope(dict(opts,mesh_strategy='local',basis_order=a.fixed_p)):res=wrap(**kwargs,compute_condition_number=True,strict_quality_gate=True)
  else:res=solver.solve_monostatic_rcs_2d_certified(**kwargs,mesh_convergence_policy=policy,execution_options=opts)
  hp_meta=res['metadata'].get('adaptive_mesh');export_solver_result(res,str(a.out/'final.grim'),source_path=a.geo.name)
except Exception as e:status='error';msg=traceback.format_exc()
elapsed=time.perf_counter()-t
np.savez_compressed(a.out/'fields.npz',**arrays)
record=dict(hp_meta=hp_meta,status=status,message=msg,wall=elapsed,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,steps=steps,gates=gates,geo_sha=hashlib.sha256(geo.encode()).hexdigest(),args=vars(a),policy=policy)
(a.out/'run.json').write_text(json.dumps(record,indent=2,default=serial))
print(a.out.name,status,round(elapsed,3),[(s['p'],s['panels'],s['n']) for s in steps],str(msg)[-100:],flush=True)
