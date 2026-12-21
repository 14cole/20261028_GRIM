"""Separate large-case end-to-end controls. All stock guards remain active."""
import time
t=time.perf_counter()
from probe import *
from shapes import geometry
import localfix
mode=sys.argv[1]
os.environ['GHOST_HMATRIX_EXPERIMENT']='standard'
if mode in ('guard','energy'): localfix.install(h,mode)
elif mode=='tenth':
    orig=h._truncation_fraction
    h._truncation_fraction=lambda targets:orig(targets)*.1
else:assert mode=='stock'
# 777 is the independent passing stock example in 0036.
seed=777 if mode=='stock' else 1108550776434041670
h.secrets=types.SimpleNamespace(randbits=lambda n:seed)
s,path,units=geometry(ROOT/'main/tools/GHOST','foil')
opts=dict(automatic_options(12.),mesh_strategy='global',basis_order=1,angle_batch_size=256,
          factorization='compressed',assembly_threads=1,blas_threads=1,rhs_compression='auto')
start=time.perf_counter()
with execution_scope(opts,limit_blas=True),compact_samples():
    z=solver.solve_monostatic_rcs_2d(s,[8.],list(range(361)),geometry_units=units,material_base_dir=path,
                                    strict_quality_gate=True,compute_condition_number=True)
end=time.perf_counter()
m=z['metadata']
assert [(v['theta_inc_deg'],v['polarization'])for v in z['samples']]==[(a,p)for a in range(361)for p in ('VV','HH')]
x=np.array([complex(o['rcs_amp_real'],o['rcs_amp_imag'])for o in z['samples']],'<c16').reshape(361,2)
assert m['dense_largest_system']==22794 and np.isfinite(x).all() and m['quality_gate']['passed'] and m['linear_backend']=='cpu_hmatrix'
res=dict(arm=mode,n=m['dense_largest_system'],seed=seed,gate=m['quality_gate']['passed'],elapsed=end-t,wall=end-start,
         rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.,condition=m['condition_est_max'],
         parts=[{k:q['compressed'].get(k)for k in ('geometry_coefficients','retained_bytes','max_rank','sampled_row_error','scaled_sampled_row_error','shared_query_targets')} for q in m['compressed_factors']],
         stages=m['runtime_profile']['stage_seconds'],fields=sha(x),correction=localfix.summary())
with open('raw/'+mode+'.npy','xb') as f:np.save(f,x,allow_pickle=False)
with open('raw/'+mode+'.json','x') as f:json.dump(res,f,allow_nan=False)
print(res)
