"""One native CPU solve. Research hooks do not alter production files."""
import os, sys, time, resource, hashlib, random
from types import SimpleNamespace
from pathlib import Path
import numpy as np
from scenes import geometry,spec
root=Path(os.environ['G'])
sys.path.insert(0,str(root/'scripts'))
import benchmark_twod_asymmetric as b
from ghost_backend.execution.options import validate_options
from ghost_backend.twod.solver import solve_bistatic_rcs_2d
from ghost_backend.compressed import hmatrix as hm
from ghost_backend.linalg.refined_lu import linear_precision

def run(name,method,inc,obs,*,n=None,threads=1,rhs='off',seed=923641,degree=None):
    n0,f,p=spec[name]
    if degree:p=degree
    snap=geometry(b,name,n or n0)
    inc,obs=list(map(float,inc)),list(map(float,obs))
    for k in list(os.environ):
        if k.startswith('GHOST_'):os.environ.pop(k)
    os.environ.update(GHOST_2D_MIRROR_LU='0', GHOST_HMATRIX_EXPERIMENT=('weighted' if method=='weighted' else 'standard'))
    hm.secrets=SimpleNamespace(randbits=random.Random(seed).getrandbits)
    opts=validate_options(dict(assembly_threads=threads,blas_threads=threads,basis_order=p,mesh_strategy='global',
        factorization='dense' if method=='dense' else 'compressed',angle_batch_size=256,rhs_compression=rhs,dense_residual_storage='auto'))
    s=time.perf_counter();c=time.process_time()
    with b.execution_scope(opts,limit_blas=True),b.compact_samples(),linear_precision('double'):
        res=solve_bistatic_rcs_2d(snap,[f],inc,obs,geometry_units='meters',material_base_dir=str(root),
                                  strict_quality_gate=False,compute_condition_number=True)
    elapsed=time.perf_counter()-s;cpu=time.process_time()-c
    meta=res['metadata']
    fields=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in res['samples']]).reshape(len(inc),len(obs),2)
    assert np.isfinite(fields).all()
    rec=dict(case=name,n=n or n0,degree=p,ghz=f,method=method,backend=meta['linear_backend'],threads=threads,rhs=rhs,seed=seed,
        incidents=len(inc),obs=len(obs),seconds=elapsed,cpu=cpu,rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        unknowns=meta['dense_largest_system'],cond=meta['condition_est_max'],gate=bool(meta['quality_gate']['passed']),
        stages=meta['runtime_profile']['stage_seconds'],digest=hashlib.sha256(fields.tobytes()).hexdigest())
    if method!='dense':
        cs=meta['compressed_factors']
        rec.update(requests=sum(u['compressed'].get('geometry_coefficients',0) for u in cs),irank=max([q['max_rank'] for u in cs for q in u['preconditioners']]+[0]),
                   ops=[{k:v for k,v in u['compressed'].items() if type(v) in (int,float,str,bool)} for u in cs])
    return fields,rec
