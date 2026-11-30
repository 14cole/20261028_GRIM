"""One research solve per process on unchanged literal polygons, both polarizations."""
import argparse
import json
import os
import resource
import sys
import time
from pathlib import Path
start=time.perf_counter()
import numpy as np
from gap_fixtures import geo, loops, ANG
p=argparse.ArgumentParser()
p.add_argument('method',choices=['n','g','s'])
p.add_argument('kind'); p.add_argument('gap',type=float);p.add_argument('freq',type=float)
p.add_argument('a',type=int);p.add_argument('b',type=int)
p.add_argument('out',type=Path);p.add_argument('--target',type=float,default=1e-3);p.add_argument('--shipping-standard',action='store_true')
args=p.parse_args();survey=Path(os.environ['SURVEY']).resolve();base=Path(os.environ['GRIM_ROOT']).resolve()
polygons=loops('twin' if args.kind=='narrow' else args.kind,args.gap)
if args.kind=='narrow': polygons[1][:,0] += (args.gap-.3)*.001
if args.kind.startswith('slot'):
 polygons=loops('twin',.3);polygons[1][:,0] += (args.gap-.3)*.001;polygons[1][:,1] += float(args.kind[4:])*.001
text=geo(polygons,-(args.b if args.method=='g' else args.a if args.method=='s' else 20))
args.out.parent.mkdir(exist_ok=True,parents=True); Path(str(args.out)+'.geo').write_text(text)
rec={'parameters':vars(args),'source':str(base),'survey':str(survey)}
try:
 if args.method=='n':
  sys.path.insert(0,str(survey));sys.path.insert(0,str(survey.parents[1]/'claude-2026-11-29/discretization-study/vendor'))
  import nystrom_pec as n
  b=n.Bodies(polygons,args.freq,args.a,args.b,0.5)
  te,ext,_=b.solve('TE',ANG,'chief');tm,_,_=b.solve('TM',ANG,'cfie'); rec.update(unknowns=len(b.z),extinction=float(ext.max()))
 else:
  sys.path.insert(0,str(base/'tools/GHOST'))
  from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
  from ghost_backend.execution.options import cpu_allocation_scope,efficient_defaults
  from ghost_backend.twod import solver
  from ghost_backend.runs.quality import accuracy_target_policy
  snap=build_geometry_snapshot(*parse_geometry(text))
  opts=dict(efficient_defaults(),assembly_threads=1,blas_threads=1)
  with cpu_allocation_scope(1):
   if args.method=='g':
    opts.update(mesh_strategy='global',basis_order=args.a,factorization='dense',mesh_grading=False)
    ans=solver.solve_monostatic_rcs_2d(geometry_snapshot=snap,frequencies_ghz=[args.freq],elevations_deg=ANG.tolist(),geometry_units='meters',execution_options=opts,strict_quality_gate=True,compute_condition_number=True)
   else:
    t=args.target; policy=accuracy_target_policy('standard')
    if not args.shipping_standard: policy.update(complex_max_limit=t,complex_rms_limit=t/2,rms_limit_db=20*t,max_abs_limit_db=100*t,phase_rms_limit_deg=200*t,phase_max_limit_deg=1000*t)
    rec['policy']=dict(policy);rec['execution_defaults']=dict(opts)
    ans=solver.solve_monostatic_rcs_2d_certified(geometry_snapshot=snap,frequencies_ghz=[args.freq],elevations_deg=ANG.tolist(),geometry_units='meters',execution_options=opts,mesh_convergence_policy=policy)
  rec.update({k:ans['metadata'].get(k) for k in ('unknown_count','panel_count','polynomial_degree','condition_est_max','mesh_convergence_certified','quality_gate')})
  te,tm=[np.array([complex(row['rcs_amp_real'],row['rcs_amp_imag']) for row in ans['co_solved_samples'][lab]]) for lab in ('VV','HH')]
 np.savez_compressed(str(args.out)+'.npz',TE=te,TM=tm,angles=ANG);rec.update(ok=True)
except Exception as exc:rec.update(ok=False,reason=str(exc))
rec.update(wall=time.perf_counter()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
Path(str(args.out)+'.json').write_text(json.dumps(rec,indent=2,default=str)+'\n')
print(args.out,rec['ok'],rec.get('reason','')[:120],round(rec['wall'],3),flush=True)
