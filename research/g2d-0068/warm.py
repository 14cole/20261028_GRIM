"""One real public multifrequency request, no external batching, all angles."""
import sys,json,time,os,types
from pathlib import Path
import numpy as np
sys.path.insert(0,'extra')
import run
from specimens import extra_case
root,k=sys.argv[1:3]
if root=='shared':
    import radial,panels
    panels.install()
    radial.install()
# Same deterministic stream for the two full requests. One stream per request.
it=iter(range(4100500,4200500))
run.h.secrets=types.SimpleNamespace(randbits=lambda bits:next(it))
seeds=[1.,2.,3.]
scene,path,u,_,degree=extra_case(run.G,k)
opts=dict(run.automatic_options(3.),basis_order=degree,assembly_threads=1,blas_threads=1)
import hashlib
solver=run.solver
track=solver._build_linear_coupled_infos
meshes=[]
def watch(m,*args,**kwargs):
    key=hashlib.sha256(np.array([n.xy for n in m.nodes],dtype='<f8').tobytes())
    key.update(np.asarray([(e.seg_type,e.ibc_flag,e.pos_mat,e.neg_mat,*e.node_ids) for e in m.elements],dtype='<i8').tobytes())
    meshes.append(key.hexdigest())
    return track(m,*args,**kwargs)
solver._build_linear_coupled_infos=watch
start=time.perf_counter()
with run.execution_scope(opts,limit_blas=True),run.compact_samples():
    result=run.solver.solve_monostatic_rcs_2d(scene,seeds,list(range(361)),geometry_units=u,
                       material_base_dir=path,strict_quality_gate=True,compute_condition_number=True)
elapsed=time.perf_counter()-start
s=result['samples']
assert [(t['frequency_ghz'],t['theta_inc_deg'],t['polarization']) for t in s]==[(f,i,p) for f in seeds for i in range(361) for p in ['VV','HH']]
v=np.asarray([complex(t['rcs_amp_real'],t['rcs_amp_imag']) for t in s],'<c16').reshape(len(seeds),361,2)
assert np.isfinite(v).all()
rows=result['metadata']['frequency_metadata']
assert len(rows)==len(seeds)
details=[]
for r,f,y in zip(rows,seeds,v,strict=True):
    m=r['metadata']
    assert m['quality_gate']['passed'] and r['frequency_ghz']==f
    details.append(dict(f=f,n=m['dense_largest_system'],backend=m['linear_backend'],cond=m['condition_est_max'],
                     fields=run.sha(y),strategy=m['mesh_strategy_used']))
d=Path('data/warm')/k
with (d/(root+'.npy')).open('xb') as h:np.save(h,v,allow_pickle=False)
with (d/(root+'.json')).open('x') as h:json.dump(dict(arm=root,case=k,details=details,mesh=meshes,seconds=elapsed,peak=run.peak()),h,allow_nan=False)
print(k,root,elapsed,run.peak(),flush=True)
