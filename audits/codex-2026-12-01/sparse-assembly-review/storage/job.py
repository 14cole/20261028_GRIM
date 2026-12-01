"""A fresh complete shipping solve with optional bypass of its proactive dense-list choice."""
from pathlib import Path
import json,sys,os,time,resource
import numpy as np
base=Path(__file__).resolve().parent
s=Path(os.environ.get('SPARSE_STUDY',base.parent/'claude/audits/claude-2026-12-01/sparse-assembly')).resolve()
main=Path(os.environ['GRIM_ROOT']).resolve()
sys.path[:0]=[str(main/'tools/GHOST'),str(s),str(s.parents[1]/'claude-2026-11-30/survey-rebuttal'),str(s.parents[1]/'claude-2026-11-30/precision-review')]
import fx, multi, shapes
from ghost_backend.compressed import hmatrix as hm
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.twod import solver
case,mode,label=sys.argv[1:4];out=base/'results'/label
audit=len(sys.argv)>4 and sys.argv[4] in ('audit','audit-only')
class AuditComplete(BaseException):pass
if mode=='cross':hm.DENSE_LIST_ENTRIES=0
else:assert mode=='stock'
orig=hm._assemble
records=[]
def assemble(oracle,targets):
    start=time.perf_counter()
    orig(oracle,targets)
    duration=time.perf_counter()-start
    items=[];centers=[]
    for t in targets:
        rows=t.far+t.dense_far
        table={str(b.row):dict(near_rows=int(b.stop-b.start),cols=len(b.columns),kind=b.kind,rank=None if b.rank is None else int(b.rank),retained=int(b.nbytes)) for b in rows}
        items.append(dict(queries=int(t.fetch_calls),entries=int(t.fetch_entries),near=int(sum(b.nbytes for b in t.near)),far_bytes=int(sum(b.nbytes for b in rows)),retained=int(t.bytes),scaled_gate=t.scaled_sampled_row_error,physical_gate=t.sampled_row_error,groups=table,dense_lists=len(t.dense_far)))
    row=dict(unknowns=targets[0].n,seconds=duration,targets=items,lists=len(items[0]['groups']));records.append(row)
    if audit:
        first=targets[0];fetch=hm._Fetcher(oracle,first.order,lambda:None)
        coverage=[{b.row:b for b in t.far+t.dense_far} for t in targets];errors=np.zeros((len(targets),2,first.n)); worst=[]
        for k,b in coverage[0].items():
            rr=np.arange(b.start,b.stop);cols=b.columns;m=np.zeros((len(targets),2))
            for j in range(0,len(rr),96):
                r=rr[j:j+96];v=fetch(r,cols)
                for i,t in enumerate(targets):
                    blk=coverage[i][k];left=blk.u[j:j+len(r)]
                    e=abs((left if blk.v is None else left@blk.v)-v[i])
                    for q,delta in enumerate((e.sum(1)/t.operator_norm,(e@t.compression_columns[cols])*t.compression_rows[r]/t.compression_norm)):
                        errors[i,q,r]+=delta;m[i,q]=max(m[i,q],max(delta))
            worst.append(float(m.max()))
        row['exhaustive']=dict(aggregate=errors.max(axis=2).tolist(),max_list=max(worst,default=0.),n_bad=sum(v>1e-11 for v in worst))
        np.savez_compressed(str(out)+'-errors.npz',errors=errors,order=first.order,checked=first.sample_rows)
        if sys.argv[4]=='audit-only':raise AuditComplete()
hm._assemble=assemble
if case=='mixed':
    text=multi.geo(*shapes.mixed(),density=40);freq=12.;units='meters';opts=dict(basis_order=1)
else:
    assert case=='foil'
    text=(base.parent/'large/airfoil.geo').read_text(encoding='utf-8-sig');freq=2.;units='inches';opts=dict(basis_order=2,mesh_grading=False,rhs_compression='auto')
snap=build_geometry_snapshot(*parse_geometry(text))
if case=='foil':snap.update(_2d_hp_coarsening=8.,_2d_hp_refinements={})
angles=np.arange(0.,360.,2.);rec=dict(case=case,mode=mode,audit=audit,affinity=sorted(os.sched_getaffinity(0)),tolerance=hm.TOLERANCE,gate=hm.OPERATOR_ERROR_LIMIT,dense_threshold=hm.DENSE_LIST_ENTRIES,assemblies=records)
try:
    with cpu_allocation_scope(1):
        r=solver.solve_monostatic_rcs_2d(snap,[freq],angles.tolist(),geometry_units=units,strict_quality_gate=True,execution_options=dict(opts,assembly_threads=1,blas_threads=1,factorization='compressed',mesh_strategy='global'))
    m=r['metadata'];rec.update(ok=True,meta={k:m.get(k) for k in ('linear_backend','panel_count','dense_largest_system','quality_gate','residual_norm_max','compressed_factors','warnings')})
    np.savez_compressed(str(out)+'.npz',angles=angles,**{p:np.asarray([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in r['co_solved_samples'][code]]) for p,code in [('TE','VV'),('TM','HH')]})
except AuditComplete:
    rec.update(ok=True,operator_only=True)
except Exception as e:
    import traceback
    rec.update(ok=False,error=str(e),trace=traceback.format_exc())
rec.update(cpu=time.process_time(),maxrss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
Path(str(out)+'.json').write_text(json.dumps(rec,indent=1,default=str)+'\n')
print(label,rec['ok'],[a['unknowns'] for a in records],rec['cpu'],rec['maxrss'])
