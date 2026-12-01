"""Native shipping Automatic or specified cubic matrix under a fresh process."""
from pathlib import Path
import numpy as np,sys,resource,json,time,os,argparse
tic=time.perf_counter()
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('case');p.add_argument('mode',choices=('auto','reference','standard'))
a=p.parse_args(); specs={n:(f,g) for n,f,g in json.loads((root/'inputs/sweep.json').read_text())}
if a.case not in specs:
 specs.update({n:(f,g) for n,f,g in json.loads((root/'inputs/variants.json').read_text())})
freq,geo=specs[a.case]
sys.path.insert(0,str(Path(os.environ['GRIM_ROOT']).resolve()/'tools/GHOST'))
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import efficient_defaults,cpu_allocation_scope
from ghost_backend.twod import solver
from ghost_backend.runs.quality import accuracy_target_policy
opts=dict(efficient_defaults(),blas_threads=1,assembly_threads=1)
pol=accuracy_target_policy('standard')
if a.mode=='auto':
 pol.update(complex_max_limit=1e-3,complex_rms_limit=.5e-3,rms_limit_db=.02,max_abs_limit_db=.1,phase_rms_limit_deg=.2,phase_max_limit_deg=1.,fine_factor=1.5)
text=(root/'inputs'/(geo+'.geo')).read_text()
if a.mode=='reference':
 src=Path(os.environ['REBUTTAL']).resolve();sys.path.insert(0,str(src));import multi,bodies
 c,m=bodies.oblique()
 if geo=='translated':c=[([np.asarray(x)+np.array([.00073,-.00113]) for x in line],l,r) for line,l,r in c]
 text=multi.geo(c,m,fixed=(1/8,12),ghz=freq)
 opts.update(basis_order=3,mesh_strategy='global',factorization='dense',rhs_compression='off')
 (root/'inputs'/f'{a.case}-p3.geo').write_text(text)
snap=build_geometry_snapshot(*parse_geometry(text))
grid=np.arange(0.,360.,2)
args=dict(geometry_snapshot=snap,geometry_units='meters',frequencies_ghz=[freq],elevations_deg=grid.tolist(),execution_options=opts)
rec=dict(case=a.case,freq=freq,mode=a.mode,policy=pol if a.mode!='reference' else None)
out=root/'results'/f'{a.case}-{a.mode}'
with cpu_allocation_scope(1):
 try:
  if a.mode=='reference':r=solver.solve_monostatic_rcs_2d(strict_quality_gate=True,compute_condition_number=True,**args)
  else:r=solver.solve_monostatic_rcs_2d_certified(mesh_convergence_policy=pol,**args)
  meta=r['metadata']
  for k in ('panel_count','polynomial_degree','dense_largest_system','quality_gate','mesh_convergence_certified','mesh_convergence','condition_est_max','residual_norm_max','linear_backend'):rec[k]=meta.get(k)
  rec['published']=True
  f={p:np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in r['co_solved_samples'][alias]]) for p,alias in [('TE','VV'),('TM','HH')]}
  np.savez_compressed(out.with_suffix('.npz'),angles=grid,**f)
 except Exception as e:
  rec.update(published=False,error=str(e))
rec['wall_s']=time.perf_counter()-tic;rec['peak_MiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
out.with_suffix('.json').write_text(json.dumps(rec,indent=2,default=str)+'\n')
print(a.case,a.mode,'published',rec['published'],rec.get('error',''),flush=True)
