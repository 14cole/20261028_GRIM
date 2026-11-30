"""New tipped-aligned P3 references on a twin whose right rectangle's y displacement is independently selected."""
import argparse,os,time,sys,resource,json
from pathlib import Path
import numpy as np
from gap_fixtures import geo,loops,ANG
p=argparse.ArgumentParser();p.add_argument('gap',type=float);p.add_argument('shift',type=float);p.add_argument('freq',type=float);p.add_argument('h',type=int);p.add_argument('depth',type=int);p.add_argument('order',type=int);p.add_argument('out',type=Path)
a=p.parse_args(); polygons=loops('twin',.3);polygons[1][:,0]+=(a.gap-.3)*.001;polygons[1][:,1]+=a.shift*.001
polys=[]
for j,vs in enumerate(polygons):
 xs=[];x=vs[:,0].max() if j==0 else vs[:,0].min()
 for v,w in zip(vs,np.roll(vs,-1,axis=0)):
  diff=w-v;knots=[0.,1.]
  if v[0]==w[0] and abs(v[0]-x)<1e-12:
   knots+=sorted(set(t for y in polygons[1-j][:,1] if 0<(t:=(y-v[1])/diff[1])<1))
  knots.sort()
  for u,vv in zip(knots[:-1],knots[1:]):
   span=(vv-u)*diff;n=max(1,int(np.ceil(np.linalg.norm(span)*a.h*a.freq/.299792458)))
   ts=np.array(sorted(set([i/n for i in range(n)]+[z for l in range(1,a.depth+1) for z in [2**(-l)/n,1-2**(-l)/n]])))
   xs.extend(v+u*diff+t*span for t in ts)
 polys.append(np.asarray(xs))
text=geo(polys,1);a.out.parent.mkdir(exist_ok=True,parents=True);Path(str(a.out)+'.geo').write_text(text);t=time.perf_counter()
sys.path.insert(0,str(Path(os.environ['GRIM_ROOT'])/'tools/GHOST'))
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope,efficient_defaults
from ghost_backend.twod import solver
try:
 opts=dict(efficient_defaults(),assembly_threads=1,blas_threads=1,mesh_strategy='global',basis_order=a.order,factorization='dense',mesh_grading=False)
 with cpu_allocation_scope(1):ans=solver.solve_monostatic_rcs_2d(geometry_snapshot=build_geometry_snapshot(*parse_geometry(text)),frequencies_ghz=[a.freq],elevations_deg=ANG.tolist(),geometry_units='meters',execution_options=opts,strict_quality_gate=True,compute_condition_number=True)
 rec={k:ans['metadata'].get(k) for k in ('unknown_count','panel_count','polynomial_degree','condition_est_max','mesh_convergence_certified','quality_gate')}
 te,tm=[np.array([complex(row['rcs_amp_real'],row['rcs_amp_imag']) for row in ans['co_solved_samples'][lab]]) for lab in ('VV','HH')]
 np.savez_compressed(str(a.out)+'.npz',angles=ANG,TE=te,TM=tm);rec.update(ok=True)
except Exception as e:rec=dict(ok=False,error=str(e))
rec.update(wall=time.perf_counter()-t,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,params=vars(a));Path(str(a.out)+'.json').write_text(json.dumps(rec,default=str,indent=2)+'\n')
