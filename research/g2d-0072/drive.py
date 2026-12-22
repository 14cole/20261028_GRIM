"""One frequency per fresh process. Preserve solver checks and capture timing-independent identifiers."""
from pathlib import Path
import sys,os,time,hashlib,json,types,warnings
root,case,ghz,where,label,policy,threads,budget,mesh=sys.argv[1:10]
batch=int(sys.argv[10]) if len(sys.argv)>10 else 256
assert 0 < batch <= 256 and (batch==256 or policy=='dense')
sys.path.insert(0,'challenge')
import run
import numpy as np
from run import sha,solver,h,sweep,automatic_options,execution_scope,compact_samples
assert root in ('stock','native','shared','repair','narrow','guard','refined','adaptive','onlycross','fast','combined','combo','faronly','tuned')
if root!='stock':
    import radial,panels
    radial.install()
    panels.install()
    if root in ('adaptive','combined','fast','combo','tuned'):
        import interval
        interval.install()
    if root in ('combined','tuned','faronly'):
        import tunedfar
        tunedfar.install()
if case in ('duet','mantle','skew400','pecnear'):
    from specimens import extra_case
    scene,path,units,nominal,deg=extra_case(run.G,case)
elif case=='airfoil':
    scene,path,units=run.portfolio.shapes.geometry(run.G,'foil')
    deg=1
else:
    scene,path,units,nominal,deg=run.specimen(case)
f=float(ghz) or float(nominal)
units_hash=hashlib.sha256(json.dumps(({k:v for k,v in scene.items() if k!='source_path'},units,f,deg),sort_keys=True).encode()).hexdigest()
seeds=[]
def draw(bits):
    seeds.append(4100500+len(seeds))
    return seeds[-1]
h.secrets=types.SimpleNamespace(randbits=draw)
track=solver._build_linear_coupled_infos
meshes=[]
def watch(m,*args,**kwargs):
    key=hashlib.sha256(np.array([n.xy for n in m.nodes],dtype='<f8').tobytes())
    key.update(np.asarray([(e.seg_type,e.ibc_flag,e.pos_mat,e.neg_mat,*e.node_ids) for e in m.elements],dtype='<i8').tobytes())
    meshes.append(key.hexdigest())
    return track(m,*args,**kwargs)
solver._build_linear_coupled_infos=watch
opts=dict(automatic_options(float(budget)),basis_order=deg,mesh_strategy=mesh,angle_batch_size=batch,
          assembly_threads=int(threads),blas_threads=int(threads),factorization=policy,
          rhs_compression='off' if policy=='dense' else 'auto')
if policy=='dense':
    opts.update(dense_residual_storage='memory')
with warnings.catch_warnings(record=True) as alerts:
    start=time.perf_counter()
    with execution_scope(opts,limit_blas=True),compact_samples():
        result=solver.solve_monostatic_rcs_2d(scene,[f],list(range(361)),geometry_units=units,material_base_dir=path,
                strict_quality_gate=True,compute_condition_number=True)
    end=time.perf_counter()
m=result['metadata']
assert m['quality_gate']['passed'] and meshes
v=result['samples']
assert [(x['theta_inc_deg'],x['polarization']) for x in v]==[(a,t) for a in range(361) for t in ('VV','HH')]
y=np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag'])for x in v],'<c16').reshape(361,2)
assert np.isfinite(y).all()
parts=[{k:t['compressed'].get(k) for k in ('shared_blocks','saved_bytes','geometry_coefficients','max_rank','retained_bytes','sampled_rows','dense_interaction_lists','shared_query_targets','sampled_row_error')} for t in m.get('compressed_factors',[]) or []]
doc=dict(arm=root,case=case,ghz=f,condition=m['condition_est_max'],fields=sha(y),scene=units_hash,mesh=meshes,
         n=m['dense_largest_system'],backend=m['linear_backend'],quality=True,rhs=m['dense_rhs_column_count'],
         proxy=getattr(h,'LAST',None),seconds=end-start,peak=run.peak(),parts=parts,stages=m['runtime_profile']['stage_seconds'],
         warnings=[type(v.message).__name__ for v in alerts],strategy=mesh,threads=int(threads),budget=float(budget),policy=policy,
         seeds=seeds,near=radial.counter if root=='shared' else {},panels=panels.calls if root=='shared' else {})
d=Path(where)
with (d/(label+'.npy')).open('xb') as fp:np.save(fp,y,allow_pickle=False)
with (d/(label+'.json')).open('x') as fp:json.dump(doc,fp,allow_nan=False)
