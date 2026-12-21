import os,sys,json,time,resource,hashlib
from pathlib import Path
from contextlib import nullcontext
from unittest.mock import patch
from run import solver,execution_scope,automatic_options,compact_samples,setup
from sample import shape
from ghost_backend.linalg.residual_spool import ResidualSpool
if sys.argv[-1]=="1":from singleuse import *
else:from ownership import *
from ghost_backend.linalg import dense
from ghost_backend.linalg import sweep
from ghost_backend.linalg.workspace import equilibrated_scaling_and_norm_1,equilibrated_backward_errors
from validate import compare
out=Path(os.environ['V'])
f,arm,order=sys.argv[1:]
dir=Path(os.environ['TMPDIR'])
if f=='nested':
    obj,d,u=shape(280,12,'grain'),None,'meters'
else:
    obj,d,u=setup('foil')
freq=1.0
storage='memory' if arm=='mem' else 'disk'
cfg=dict(automatic_options(4.),assembly_threads=1,blas_threads=1,mesh_strategy='global',
         factorization='dense',angle_batch_size=32,rhs_compression='off',dense_residual_storage=storage)
events=[];solves=[];spools=[];sol=sweep.solve;spool=ResidualSpool.__init__
def record(sp,m,*args,**kwargs):
    spools.append([len(m),m.nbytes])
    return spool(sp,m,*args,**kwargs)
def check(fa,rhs,*a,**kwargs):
    res=sol(fa,rhs,*a,**kwargs)
    solves.append(hashlib.sha256(res.tobytes()).hexdigest())
    return res
t=time.perf_counter()
with execution_scope(cfg,limit_blas=True),compact_samples(),patch.object(sweep,'solve',check),patch.object(ResidualSpool,'__init__',record), (trial(events) if arm=='watch' else nullcontext()):
    res=solver(obj,[freq],list(range(64)),geometry_units=u,material_base_dir=d,strict_quality_gate=True,compute_condition_number=True)
elapsed=time.perf_counter()-t
samples=np.array([complex(q['rcs_amp_real'],q['rcs_amp_imag']) for q in res['samples']]).reshape(64,2)
m=res['metadata']
record=dict(case=f,mode=arm,n=m['dense_largest_system'],measure=order,observations=events,wall=elapsed,
    spools=spools,solves=solves,rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
    condition=m['condition_est_max'],gate=m['quality_gate']['passed'],sha=hashlib.sha256(samples.tobytes()).hexdigest())
print(f,arm,record,flush=True)
assert len(spools)==(0 if storage=='memory' else 2)
assert len(events)==(2 if arm=='watch' else 0)
assert all(q['old']==q['new'] for q in events)
if order=='2':assert all(q['owned'] for q in events)
assert np.isfinite(samples).all() and len(solves)==4
(out/('disk-'+f+'-'+arm+'-'+order+'.json')).write_text(json.dumps(record))
