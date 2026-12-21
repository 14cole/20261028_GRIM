"""One G2D-0041 child. All data and code are local. Use -B and the pinned panel."""
import sys, time, os, hashlib, json, resource, warnings, types, traceback
from pathlib import Path
import numpy as np
from cases import make

def sha(a):
    return hashlib.sha256(a).hexdigest()
def perform(root,case,arm,mode,rep,tmp):
    sys.path.insert(0,str(root))
    from ghost_backend.execution.options import execution_scope,automatic_options
    from ghost_backend.twod import solver
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.compressed import hmatrix
    from ghost_backend.twod.assembly.native import near
    from ghost_backend.linalg import sweep
    s,folder,units,ghz,cap,deg=make(root,case)
    scene=sha(json.dumps(({k:v for k,v in s.items() if k!='source_path'},units),sort_keys=True).encode())
    old=solver._build_linear_coupled_infos
    meshes=[]
    def trace(m,*a,**kw):
        h=hashlib.sha256(np.array([n.xy for n in m.nodes],dtype='<f8').tobytes())
        h.update(np.asarray([(e.seg_type,e.ibc_flag,e.pos_mat,e.neg_mat,*e.node_ids) for e in m.elements],dtype='<i8').tobytes())
        meshes.append(h.hexdigest())
        return old(m,*a,**kw)
    solver._build_linear_coupled_infos=trace
    # Only replace the H-matrix sample draw, leaving all validation work enabled.
    seeds=[]
    def draw(bits):
        assert bits==63
        seeds.append(4100500+100*rep+len(seeds))
        return seeds[-1]
    hmatrix.secrets=types.SimpleNamespace(randbits=draw)
    opts=dict(automatic_options(cap),assembly_threads=1,blas_threads=1,basis_order=deg,mesh_strategy='global',angle_batch_size=256)
    calls={}
    batches=[]
    if arm=='trial':
        def counted(fn,label):
            def f(*a,**kw):
                result=fn(*a,**kw)
                if result is not None:calls[label]=calls.get(label,0)+1
                return result
            return f
        for name in ('p1_fixed','p1_touching'):
            setattr(near,name,counted(getattr(near,name),name))
    if mode!='time':
        from audit import attach
        attach(sweep,mode,arm,tmp,batches,opts)
    start=time.perf_counter()
    with execution_scope(opts,limit_blas=True),compact_samples():
        z=solver.solve_monostatic_rcs_2d(s,[ghz],list(range(361)),geometry_units=units,
            material_base_dir=folder,strict_quality_gate=True,compute_condition_number=True)
    wall=time.perf_counter()-start
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    m=z['metadata']
    assert sorted(set(meshes)) and len(set(meshes))==1
    assert [(a['frequency_ghz'],a['theta_inc_deg'],a['polarization']) for a in z['samples']]==[(ghz,i,p) for i in range(361) for p in ('VV','HH')]
    x=np.array([complex(a['rcs_amp_real'],a['rcs_amp_imag']) for a in z['samples']],'<c16').reshape(361,2)
    assert np.isfinite(x).all()
    if mode!='time':np.save(tmp/(arm+'.npy'),x,allow_pickle=False)
    def small(t,keys):return {k:t[k] for k in keys.split() if k in t}
    factors=[]
    for f in m.get('compressed_factors') or []:
        c=f['compressed']
        row=small(c,'operator retained_bytes max_rank near_bytes far_bytes geometry_queries geometry_coefficients near_coefficients dense_interaction_lists interaction_lists validation_seed sampled_rows storage_budget')
        row.update(small(f,'max_sampled_backward_error max_backward_error gmres_columns max_refinements refinement_steps'))
        row['inverse']=[small(p,'bytes max_rank') for p in f['preconditioners']]
        factors.append(row)
    sel=m.get('backend_selection') or {}
    return dict(scene=scene,mesh=meshes[0],mesh_count=len(meshes),n=m['dense_largest_system'],degree=deg,GHz=ghz,cap=cap,
        backend=m['linear_backend'],policy=small(sel,'requested selected preferred margin_applied dense_peak_gib'),
        forecasts={k:v.get('peak_gb') for k,v in sel.get('candidates',{}).items()},retries=len(sel.get('failed_attempts',[])),
        stages=m['runtime_profile']['stage_seconds'],seconds=wall,peak=peak,condition=m['condition_est_max'],
        quality=m['quality_gate']['passed'],fields=sha(x.tobytes()),factors=factors,
        angle=m.get('sweep_compression'),rhs=m['dense_rhs_column_count'],calls=calls,seeds=seeds,batches=batches,
        warnings=m.get('warning_count'),precision=str(x.dtype))
if __name__=='__main__':
    root,case,arm,mode,rep,tmp=sys.argv[1:]
    try:
        result=perform(Path(root),case,arm,mode,int(rep),Path(tmp))
    except Exception as e:
        import re
        result=dict(error=type(e).__name__,message=re.sub(r'/[^ ]+','<local>',str(e))[:440],
                    origin=[(Path(t.filename).name,t.lineno,t.name) for t in traceback.extract_tb(e.__traceback__)[-4:]])
    print(json.dumps(result,allow_nan=False))
