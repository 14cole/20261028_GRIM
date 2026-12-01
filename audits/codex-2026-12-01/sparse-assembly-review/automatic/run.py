"""Run a complete public Automatic job and optionally audit every far operator entry."""
from pathlib import Path
import os,sys,hashlib,json,time,resource
import numpy as np
root=Path(__file__).resolve().parent
survey=Path(os.getenv('SPARSE',root.parent/'claude/audits/claude-2026-12-01/sparse-assembly')).resolve()
a=survey.parents[1]
sys.path[:0]=[str(survey),str(a/'claude-2026-11-30/survey-rebuttal'),str(a/'claude-2026-11-30/precision-review')]
import fx,multi,shapes,nested,exhaustive
import ghost_backend.compressed.hmatrix as hm
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope,efficient_defaults
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.twod import solver
angles=np.arange(0.,360.,2.)
mode=sys.argv[1]; dest=root/'results'/sys.argv[2]; examine='audit' in sys.argv[3:]
def write(name,obj):
    dest.with_name(dest.name+name).write_text(json.dumps(obj,indent=1,default=lambda x:x.tolist() if isinstance(x,np.ndarray) else str(x))+'\n')
def fingerprint(x):
    return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
def assess(targets,record):
    src=exhaustive.CHECK_ORACLE[0]; mesh=getattr(src,'oracles',[src])[0].mesh
    record['physical_mesh']={key:fingerprint(arr) for key,arr in {
        'nodes':[node.xy for node in mesh.nodes],
        'elements':[[e.seg_type,e.ibc_flag,e.pos_mat,e.neg_mat,*e.node_ids] for e in mesh.elements],
        'order':targets[0].order, 'sample':targets[0].sample_rows}.items()}
    if 'substitute' in sys.argv[3:]:
        from substitute import replace
        receipts=json.loads((root/'results'/'nested-operators.json').read_text())
        matched=next(r for r in receipts if r['unknowns']==targets[0].n and r['physical_mesh']==record['physical_mesh'])
        record['intervention']=replace(matched['complete_far']['blocks'],src,targets,hm,nested._shipping_call)
    if not examine:return
    t0=time.perf_counter()
    first=targets[0]
    fetch=hm._Fetcher(src,first.order,lambda:None)
    blocks=[{b.row:b for b in t.far+t.dense_far} for t in targets]
    sums=np.zeros((len(targets),2,first.n))
    summary=[]
    for k,block in blocks[0].items():
        pos=np.arange(block.start,block.stop);cols=block.columns
        item=np.zeros((len(targets),2)); inf=np.zeros((len(targets),2),int); fr=[]
        for s in range(0,len(pos),32):
            rows=pos[s:s+32]; vs=nested._shipping_call(fetch,rows,cols)
            for i,(v,t) in enumerate(zip(vs,targets)):
                b=blocks[i][k]
                approx=b.u[s:s+len(rows)] if b.v is None else b.u[s:s+len(rows)]@b.v
                err=abs(approx-v)
                raw=err.sum(axis=1)/t.operator_norm
                scaled=((err*t.compression_columns[cols][None,:]).sum(axis=1)*t.compression_rows[rows])/t.compression_norm
                for j,h in enumerate((raw,scaled)):
                    sums[i,j,rows]+=h
                    if h.max()>item[i,j]:
                        item[i,j]=float(h.max());inf[i,j]=int(rows[np.argmax(h)])
        summary.append(dict(cluster=k,level=int(first.tree.level[k]),m=len(pos),n=len(cols),max_error=item.tolist(),worst_tree_row=inf.tolist()))
    record['complete_far']=dict(blocks=summary,aggregate=sums.max(axis=2).tolist(),worst_row=np.argmax(sums,axis=2).tolist(),elapsed_s=time.perf_counter()-t0)
    np.savez_compressed(str(dest)+'-rows-'+str(first.n)+'.npz',normalized_far_row_errors=sums,sampled_rows=first.sample_rows,order=first.order)
    write('-operators.json',nested.RECORDS)
if mode in ('shipping','nested'):
    nested.install(mode);nested.HOOK[0]=assess
    # Keep original gate, assembly, basis construction and decisions. Remove phase counter from exact post-check.
text=multi.geo(*shapes.mixed(),density=40);(root/'mixed.geo').write_text(text)
rungs=[]
def channel_fields(res):
    return {pol:np.array([complex(z['rcs_amp_real'],z['rcs_amp_imag']) for z in res['co_solved_samples'][lbl]]) for lbl,pol in [('VV','TE'),('HH','TM')]}
orig=solver.solve_monostatic_rcs_2d
def rung(*args,**kw):
    r=orig(*args,**kw);m=r['metadata'];f=channel_fields(r)
    np.savez_compressed(str(dest)+'-rung-'+str(len(rungs))+'.npz',angles=angles,**f)
    rungs.append(dict(panels=m['panel_count'],unknowns=m['dense_largest_system'],degree=m['polynomial_degree'],condition=m.get('condition_number'),residual=m.get('residual_norm_max'),stage=m.get('runtime_profile')))
    return r
solver.solve_monostatic_rcs_2d=rung
t0=time.perf_counter()
opts=dict(efficient_defaults(),assembly_threads=1,blas_threads=1,factorization='dense' if mode=='dense' else 'compressed')
with cpu_allocation_scope(1):
    r=solver.solve_monostatic_rcs_2d_certified(geometry_snapshot=build_geometry_snapshot(*parse_geometry(text)),frequencies_ghz=[24.],elevations_deg=angles.tolist(),geometry_units='meters',mesh_convergence_policy=accuracy_target_policy('standard'),execution_options=opts)
m=r['metadata']
np.savez_compressed(str(dest)+'.npz',angles=angles,**channel_fields(r))
write('.json',dict(mode=mode,rungs=rungs,instrumented_s=time.perf_counter()-t0,peak_process_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,metadata=m,operators=nested.RECORDS))
print(mode, rungs[-1]['panels'] if rungs else m.get('panel_count'),m['linear_backend'],m['residual_norm_max'],flush=True)
