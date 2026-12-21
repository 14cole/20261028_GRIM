"""Manual smoke comparison with a new output filename. Imports from 28d992d src."""
import sys,hashlib,time,json
import numpy as np
from contextlib import nullcontext
from unittest.mock import patch
from run import setup,solver,execution_scope,automatic_options,compact_samples
from sample import shape
from ghost_backend.linalg import sweep
from ghost_backend.linalg.residual_spool import ResidualSpool
from spool_trace import observe,mb

def run(f,arm):
    events,solutions,sizes=[],[],[]
    if f=='nested':obj,d,u=shape(280,12,'grain'),None,'meters'
    elif f=='foil':obj,d,u=setup('foil')
    else:raise ValueError(f)
    storage='memory' if arm=='memory' else 'disk'
    settings=dict(automatic_options(4.),assembly_threads=1,blas_threads=1,mesh_strategy='global',
                  factorization='dense',angle_batch_size=32,rhs_compression='off',dense_residual_storage=storage)
    solve,spool=sweep.solve,ResidualSpool.__init__
    def capture(fa,b,*a,**kw):
        x=solve(fa,b,*a,**kw)
        solutions.append(hashlib.sha256(x.tobytes()).hexdigest())
        return x
    def record(sp,m,*a,**kw):
        sizes.append(m.nbytes)
        return spool(sp,m,*a,**kw)
    start=time.perf_counter()
    with execution_scope(settings,limit_blas=True),compact_samples(),patch.object(sweep,'solve',capture),patch.object(ResidualSpool,'__init__',record),(observe(events) if arm=='trace' else nullcontext()):
        result=solver(obj,[1.],list(range(64)),geometry_units=u,material_base_dir=d,strict_quality_gate=True,compute_condition_number=True)
    elapsed=time.perf_counter()-start
    vals=np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in result['samples']]).reshape(64,2)
    m=result['metadata']
    assert np.isfinite(vals).all() and len(solutions)==4 and m['quality_gate']['passed']
    assert len(sizes)==(0 if storage=='memory' else 2)
    rss=None
    if sys.platform.startswith('linux'):
        import resource
        rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    return dict(case=f,arm=arm,events=events,hash=hashlib.sha256(vals.tobytes()).hexdigest(),solutions=solutions,n=m['dense_largest_system'],condition=m['condition_est_max'],wall=elapsed,peak_mib=rss,sizes=sizes)
if __name__=='__main__':
    answer=run(sys.argv[1],sys.argv[2])
    with open(sys.argv[3],'x') as f:json.dump(answer,f,allow_nan=False,indent=1)
