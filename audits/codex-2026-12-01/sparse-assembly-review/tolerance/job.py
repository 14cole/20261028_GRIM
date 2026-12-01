"""Run the production public solver, optionally examining every assembled far-list entry."""
import argparse,json,os,resource,sys,time,traceback
from pathlib import Path
tic=time.perf_counter()
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('name');p.add_argument('mode',choices=['fixed','auto','dense','ref']);p.add_argument('tol',type=float);p.add_argument('gate',type=float)
p.add_argument('density',type=int);p.add_argument('--audit',action='store_true');p.add_argument('--layers',type=int,default=0)
a=p.parse_args();dst=root/'results'/a.name
sys.path.insert(0,str(Path(os.environ['GRIM_ROOT']).resolve()/'tools/GHOST'))
import numpy as np
from ghost_backend.compressed import hmatrix as h
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope, efficient_defaults
from ghost_backend.twod import solver
from ghost_backend.runs.quality import accuracy_target_policy
from fixture import geometry
orig=h._assemble;validate=h.HMatrixOperator._validate
records=[];pending=[]
def subcheck(t):
    fetch=h._Fetcher(t.oracle,t.order,lambda:None)
    raw=np.zeros(t.n);scaled=np.zeros(t.n)
    blocks=[]
    arrays={}
    for b in t.far+t.dense_far:
        ix=np.arange(b.start,b.stop)
        ex=fetch(ix,b.columns)[0]
        err=np.abs(ex-b.values())
        rel=err.sum(axis=1)/t.operator_norm
        s=err@t.compression_columns[b.columns]*t.compression_rows[ix]/t.compression_norm
        raw[ix]+=rel;scaled[ix]+=s
        scaled_error=err*t.compression_rows[ix,None]*t.compression_columns[b.columns][None,:]
        allowed=t.tolerance*t.compression_norm*np.sqrt(len(ix)/len(b.columns))
        arrays[f'block{int(b.row)}_raw']=rel
        arrays[f'block{int(b.row)}_scaled']=s
        blocks.append(dict(id=int(b.row),size=[len(ix),len(b.columns)],rank=b.rank,max=float(rel.max()),scaled=float(s.max()),mean=float(rel.mean()),scaled_mean=float(s.mean()),scaled_Frobenius_over_list_target=float(np.linalg.norm(scaled_error)/allowed)))
    if a.name=='witness':
        arrays.update(all_raw=raw,all_scaled=scaled,sample_rows=t.sample_rows,original_row=t.order)
        np.savez_compressed(str(dst)+f'-op{len(records)-1}-pol{len(records[-1]["exhaustive"])}.npz',**arrays)
    fmax=lambda k:max((b[k] for b in blocks),default=0.)
    return dict(entries=fetch.entries,lists=blocks,max_list=fmax('max'),max_scaled_list=fmax('scaled'),max_total_row=float(max(raw)),max_scaled_row=float(max(scaled)),
            bad_lists_release=sum(b['max']>1e-11 for b in blocks),bad_lists_gate=sum(b['max']>a.gate for b in blocks))
def validation(t):
    try:validate(t)
    except h.HMatrixRejected as e:
        if not a.audit:raise
        pending.append(e)
    finally:
        if a.audit:records[-1]['exhaustive'].append(subcheck(t))
h.HMatrixOperator._validate=validation
init=h.HMatrixOperator.__init__
def init_with_tolerance(self,*args,**kw):
    kw.setdefault('tolerance',a.tol)
    init(self,*args,**kw)
h.HMatrixOperator.__init__=init_with_tolerance
def assemble(oracle,targets):
    row=dict(n=targets[0].n,tolerance=targets[0].tolerance,targets=len(targets),exhaustive=[])
    records.append(row);t0=time.perf_counter()
    try:
        orig(oracle,targets)
        if pending:raise pending.pop(0)
    except h.HMatrixRejected as exc:
        row['rejection']=str(exc);raise
    finally:
        pending.clear()
        row['assembly_s']=time.perf_counter()-t0
        row['stats']=[dict(entries=getattr(t,'fetch_entries',None),near_exact_entries=sum(int(b.stop-b.start)*len(b.columns) for b in t.near),sample_exact_entries=int(len(t.sample_rows)*t.n),rank=sum(int(b.rank) for b in t.far),far=len(t.far),dense_far=len(t.dense_far),stored_MiB=t.bytes/1024**2,sample_error=getattr(t,'sampled_row_error',None),scaled_sample_error=getattr(t,'scaled_sampled_row_error',None)) for t in targets]
h._assemble=assemble;h.OPERATOR_ERROR_LIMIT=a.gate
grid=np.arange(0.,360.,2)
text=geometry(a.density,a.layers)
if a.layers: (root/('offset-'+str(a.density)+'-layers'+str(a.layers)+'.geo')).write_text(text)
snap=build_geometry_snapshot(*parse_geometry(text))
opts=dict(efficient_defaults(),factorization='dense' if a.mode in ('dense','ref') else 'compressed',assembly_threads=1,blas_threads=1)
if a.mode!='auto':opts.update(basis_order=3 if a.mode=='ref' else 1,mesh_strategy='global',mesh_grading=False)
args=dict(geometry_snapshot=snap,geometry_units='meters',frequencies_ghz=[7.3],elevations_deg=grid.tolist(),execution_options=opts)
rec=dict(mode=a.mode,degree=opts.get('basis_order'),density=a.density,graded_layers=a.layers,list_tol=a.tol,operator_gate=a.gate,audit=a.audit,affinity=sorted(os.sched_getaffinity(0)),operators=records)
try:
    with cpu_allocation_scope(1):
        if a.mode=='auto':out=solver.solve_monostatic_rcs_2d_certified(mesh_convergence_policy=accuracy_target_policy('standard'),**args)
        else:out=solver.solve_monostatic_rcs_2d(strict_quality_gate=True,compute_condition_number=True,**args)
    m=out['metadata'];rec.update(published=True,metadata={k:m.get(k) for k in ('panel_count','polynomial_degree','dense_largest_system','quality_gate','mesh_convergence_certified','mesh_convergence','condition_est_max','residual_norm_max','linear_backend')})
    np.savez_compressed(str(dst)+'.npz',angles=grid,**{pol:np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in out['co_solved_samples'][label]]) for pol,label in [('TE','VV'),('TM','HH')]})
except Exception as exc:
    rec.update(published=False,error=str(exc),traceback=traceback.format_exc())
rec.update(worker_s=time.perf_counter()-tic,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
Path(str(dst)+'.json').write_text(json.dumps(rec,indent=2,default=lambda v:v.item() if hasattr(v,'item') else str(v))+'\n')
print(a.name,rec['published'],round(rec['worker_s'],3),[(op['n'],op['stats'][0]['far'],op.get('rejection','')) for op in records],rec.get('error',''),flush=True)
