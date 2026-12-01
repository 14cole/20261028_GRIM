"""Fresh fixed-P1 180-angle complete job on the original mixed material boundary."""
from pathlib import Path
import os,sys,time,json,resource
t0=time.perf_counter()
import numpy as np
root=Path(__file__).resolve().parent
s=Path(os.getenv('SPARSE',root.parent/'claude/audits/claude-2026-12-01/sparse-assembly')).resolve();a=s.parents[1]
sys.path[:0]=[str(s),str(a/'claude-2026-11-30/survey-rebuttal'),str(a/'claude-2026-11-30/precision-review')]
import fx,multi,shapes
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.twod import solver
from ghost_backend.compressed import hmatrix as hm
tag,tol,gate=sys.argv[1:4];tol,gate=float(tol),float(gate);dest=root/'results'/tag
logs=[]
# Retain the system's default-bound constructor on the baseline.
if tol!=hm.TOLERANCE:
    initial=hm.HMatrixOperator.__init__
    def set_tol(self,*args,**kw):
        kw.setdefault('tolerance',tol)
        return initial(self,*args,**kw)
    hm.HMatrixOperator.__init__=set_tol
hm.OPERATOR_ERROR_LIMIT=gate
orig=hm._assemble
def observe(oracle,targets):
    st=time.perf_counter()
    try:return orig(oracle,targets)
    finally:
        logs.append(dict(n=targets[0].n,seconds=time.perf_counter()-st,tol=targets[0].tolerance,stats=[dict(entries=getattr(t,'fetch_entries',0),near=t.near_rows if hasattr(t,'near_rows') else len(t.near),physical=getattr(t,'sampled_row_error',None),scaled=getattr(t,'scaled_sampled_row_error',None),rank=sum(b.rank for b in t.far),far=len(t.far)) for t in targets]))
hm._assemble=observe
foil=os.getenv('STOCK_AIRFOIL')=='1'
if foil:
    geo=(root/'airfoil.geo').read_text(encoding='utf-8-sig')
else:
    geo=multi.geo(*shapes.mixed(),density=40);(root/'mixed.geo').write_text(geo)
snapshot=build_geometry_snapshot(*parse_geometry(geo))
if foil:snapshot.update(_2d_hp_coarsening=8.,_2d_hp_refinements={})
backend='dense' if os.getenv('DENSE_CONTROL')=='1' else 'compressed'
options=dict(assembly_threads=1,blas_threads=1,mesh_strategy='global',basis_order=2 if foil else 1,factorization=backend)
if foil:options.update(mesh_grading=False,rhs_compression='auto')
angles=np.arange(0.,360.,2.)
rec=dict(tol=tol,gate=gate,assembly=logs,threads=1,fixture="airfoil" if foil else "mixed",requested_backend=backend)
try:
    with cpu_allocation_scope(1):
        r=solver.solve_monostatic_rcs_2d(snapshot,[2. if foil else 24.],angles.tolist(),geometry_units='inches' if foil else 'meters',strict_quality_gate=True,execution_options=options)
    m=r['metadata'];rec.update(published=True,metadata={k:m.get(k) for k in ('panel_count','dense_largest_system','linear_backend','condition_est_max','residual_norm_max','compressed_factors','quality_gate','runtime_profile','warnings')})
    f={p:np.asarray([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in r['co_solved_samples'][c]]) for c,p in [('VV','TE'),('HH','TM')]}
    np.savez_compressed(str(dest)+'.npz',angles=angles,**f)
except Exception as e:
    import traceback
    rec.update(published=False,error=str(e),trace=traceback.format_exc())
rec.update(worker_s=time.perf_counter()-t0,process_cpu_s=time.process_time(),affinity=sorted(os.sched_getaffinity(0)),peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
Path(str(dest)+'.json').write_text(json.dumps(rec,default=str,indent=1)+'\n')
print(tag,rec['published'],round(rec['worker_s'],2),[round(a['seconds'],2) for a in logs],flush=True)
